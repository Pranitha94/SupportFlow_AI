"""Reproducible CPU baseline; joblib is read only from our fixed trusted local path."""
import errno
import json,os
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import accuracy_score,f1_score,classification_report,confusion_matrix
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from time import sleep

_thread_lock=Lock()

@contextmanager
def artifact_lock():
    """OS-owned lock: shared by workers, released even if a worker crashes.

    Artifacts must live on a local filesystem with working OS file locks.
    The lock file is permanent: unlinking it would break mutual exclusion.
    """
    with _thread_lock:
        MODEL_PATH.parent.mkdir(parents=True,exist_ok=True)
        with open(MODEL_PATH.with_suffix('.lock'),'a+b') as lock:
            if os.name=='nt':
                import msvcrt
                lock.seek(0,os.SEEK_END)
                if not lock.tell(): lock.write(b'0'); lock.flush()
                lock.seek(0)
                while True:
                    try:
                        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                        break
                    except OSError as exc:
                        if exc.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK): raise
                        sleep(0.05)
            else:
                import fcntl
                fcntl.flock(lock,fcntl.LOCK_EX)
            try: yield
            finally:
                if os.name=='nt':
                    lock.seek(0); msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
                else: fcntl.flock(lock,fcntl.LOCK_UN)
ROOT=Path(__file__).resolve().parents[1]
MODEL_PATH=ROOT/'artifacts/classifier.joblib'
METRICS_PATH=ROOT/'artifacts/model_metrics.json'
@contextmanager
def staged_file(target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=target.parent,prefix=target.name+'.',suffix='.tmp',delete=False) as file:
        path=Path(file.name)
    try: yield path
    finally: path.unlink(missing_ok=True)

LABELS=['account','billing','general','technical']
def train():
    with artifact_lock():
        return _train()

def _train():
    data=json.loads((ROOT/'data/synthetic_scenarios.json').read_text(encoding='utf-8'))
    rows=data['rows']; x=[r['text'] for r in rows]; y=[r['category'] for r in rows]; groups=[r['group'] for r in rows]
    train_idx,test_idx=next(StratifiedGroupKFold(n_splits=4,shuffle=True,random_state=42).split(x,y,groups))
    model=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('classifier',LogisticRegression(C=4,random_state=42,max_iter=1000))])
    model.fit([x[i] for i in train_idx],[y[i] for i in train_idx]); truth=[y[i] for i in test_idx]; predictions=model.predict([x[i] for i in test_idx])
    report={'accuracy':float(accuracy_score(truth,predictions)),'macro_f1':float(f1_score(truth,predictions,labels=LABELS,average='macro',zero_division=0)),'per_class':classification_report(truth,predictions,labels=LABELS,output_dict=True,zero_division=0),'confusion_matrix':confusion_matrix(truth,predictions,labels=LABELS).tolist(),'labels':LABELS,'train_size':len(train_idx),'test_size':len(test_idx),'train_groups':[groups[i] for i in train_idx],'test_groups':[groups[i] for i in test_idx],'random_seed':42,'review_threshold':0.65,'evaluation':'Group-disjoint holdout; small synthetic data only. Not production accuracy.','provenance':data['provenance']}
    # Stage both files before replacing either; readers use the same OS lock.
    with staged_file(MODEL_PATH) as model_tmp, staged_file(METRICS_PATH) as metrics_tmp:
        joblib.dump(model,model_tmp)
        metrics_tmp.write_text(json.dumps(report,indent=2),encoding='utf-8')
        os.replace(model_tmp,MODEL_PATH)
        os.replace(metrics_tmp,METRICS_PATH)
    return report
def metrics():
    with artifact_lock():
        if not MODEL_PATH.exists() or not METRICS_PATH.exists(): _train()
        return json.loads(METRICS_PATH.read_text(encoding='utf-8'))
def predict(text):
    metrics()
    with artifact_lock():
        model=joblib.load(MODEL_PATH)
    scores=model.predict_proba([text])[0]; idx=int(scores.argmax()); confidence=float(scores[idx])
    return {'category':str(model.classes_[idx]),'confidence':confidence,'needs_review':confidence<0.65}
if __name__=='__main__': print(json.dumps(train(),indent=2))
