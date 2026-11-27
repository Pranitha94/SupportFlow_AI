import json
import multiprocessing
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock
import pytest
from backend.ml import train,predict


def test_simultaneous_cold_start_publishes_once(tmp_path,monkeypatch):
    import backend.ml as ml
    monkeypatch.setattr(ml,'MODEL_PATH',tmp_path/'model.joblib')
    monkeypatch.setattr(ml,'METRICS_PATH',tmp_path/'metrics.json')
    written=Event(); release=Event(); second_started=Event(); counter_lock=Lock()
    original=ml.joblib.dump; calls=[]
    def paused_dump(*args,**kwargs):
        result=original(*args,**kwargs)
        with counter_lock:
            calls.append(1); first=len(calls)==1
        if first:
            written.set()
            assert release.wait(10)
        return result
    monkeypatch.setattr(ml.joblib,'dump',paused_dump)
    def second():
        second_started.set()
        return ml.metrics()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(ml.metrics)
        assert written.wait(10)
        b=pool.submit(second)
        assert second_started.wait(10)
        # Give the competing caller time to reach publication; always release.
        try:
            b.result(timeout=0.5)
        except TimeoutError:
            pass
        finally:
            release.set()
        reports=[a.result(timeout=10),b.result(timeout=10)]
    assert len(calls)==1
    assert reports[0]==reports[1]==json.loads(ml.METRICS_PATH.read_text())
    assert ml.predict('duplicate invoice')['category'] in ml.LABELS



def cold_start_worker(directory,barrier,results):
    import backend.ml as ml
    ml.MODEL_PATH=Path(directory)/'model.joblib'
    ml.METRICS_PATH=Path(directory)/'metrics.json'
    original=ml.joblib.dump
    def slow_dump(*args,**kwargs):
        (Path(directory)/f'trained-{os.getpid()}').touch()
        time.sleep(0.3)
        return original(*args,**kwargs)
    ml.joblib.dump=slow_dump
    try:
        barrier.wait(timeout=15)
        report=ml.metrics()
        results.put(('ok',report['train_size']))
    except Exception as exc:
        results.put(('error',repr(exc)))


def test_cold_start_is_serialized_across_processes(tmp_path):
    context=multiprocessing.get_context('spawn')
    barrier=context.Barrier(2); results=context.Queue()
    workers=[context.Process(target=cold_start_worker,args=(str(tmp_path),barrier,results)) for _ in range(2)]
    try:
        for worker in workers: worker.start()
        outcomes=[results.get(timeout=30) for _ in workers]
        for worker in workers:
            worker.join(timeout=10)
            assert worker.exitcode==0
        assert outcomes==[('ok',48),('ok',48)]
        assert len(list(tmp_path.glob('trained-*')))==1
        assert json.loads((tmp_path/'metrics.json').read_text())['train_size']==48
    finally:
        for worker in workers:
            if worker.is_alive(): worker.terminate(); worker.join(timeout=10)
        results.close()


def test_failed_metrics_publication_preserves_complete_report(tmp_path,monkeypatch):
    import backend.ml as ml
    monkeypatch.setattr(ml,'MODEL_PATH',tmp_path/'model.joblib')
    monkeypatch.setattr(ml,'METRICS_PATH',tmp_path/'metrics.json')
    previous=ml.train()
    original=Path.write_text
    def interrupted(path,text,*args,**kwargs):
        if path.parent==tmp_path and path!=ml.MODEL_PATH:
            original(path,'{',*args,**kwargs)
            raise OSError('synthetic interrupted metrics write')
        return original(path,text,*args,**kwargs)
    monkeypatch.setattr(Path,'write_text',interrupted)
    with pytest.raises(OSError,match='synthetic interrupted'):
        ml.train()
    assert json.loads(ml.METRICS_PATH.read_text())==previous

def test_model_read_cannot_overlap_publication(tmp_path,monkeypatch):
    import backend.ml as ml
    monkeypatch.setattr(ml,'MODEL_PATH',tmp_path/'model.joblib')
    monkeypatch.setattr(ml,'METRICS_PATH',tmp_path/'metrics.json')
    ml.train()
    reading=Event(); release=Event()
    load=ml.joblib.load; dump=ml.joblib.dump
    def paused_load(*args,**kwargs):
        reading.set()
        assert release.wait(10)
        result=load(*args,**kwargs)
        reading.clear()
        return result
    def checked_dump(*args,**kwargs):
        assert not reading.is_set(), 'Publication overlapped a model file reader'
        return dump(*args,**kwargs)
    monkeypatch.setattr(ml.joblib,'load',paused_load)
    monkeypatch.setattr(ml.joblib,'dump',checked_dump)
    with ThreadPoolExecutor(max_workers=2) as pool:
        prediction=pool.submit(ml.predict,'duplicate invoice')
        assert reading.wait(10)
        training=pool.submit(ml.train)
        try:
            training.result(timeout=0.5)
        except TimeoutError:
            pass
        finally:
            release.set()
        assert prediction.result(timeout=10)['category'] in ml.LABELS
        assert training.result(timeout=10)['train_size']==48


def test_group_disjoint_reproducible_training(tmp_path,monkeypatch):
    monkeypatch.setattr('backend.ml.MODEL_PATH',tmp_path/'model.joblib')
    monkeypatch.setattr('backend.ml.METRICS_PATH',tmp_path/'metrics.json')
    first=train(); second=train()
    assert first==second
    assert set(first['train_groups']).isdisjoint(first['test_groups'])
    assert first['train_size']+first['test_size']==64
    assert len(first['confusion_matrix'])==4
    assert 0<=first['macro_f1']<=1 and 0<=first['accuracy']<=1
    result=predict('The invoice payment was charged twice')
    assert result['category'] in first['labels'] and 0<=result['confidence']<=1
    assert isinstance(result['needs_review'],bool)
