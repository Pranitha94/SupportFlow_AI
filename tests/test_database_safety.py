"""Collection must refuse a demo URL before any destructive fixtures run."""
import os
import subprocess
import sys
from pathlib import Path


def test_test_runner_refuses_demo_database_before_collection():
    env = dict(os.environ, TEST_DATABASE_URL='postgresql+psycopg://supportflow:local_only@127.0.0.1:5433/supportflow')
    result = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', '-q', 'tests/test_auth.py'], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert 'Refusing destructive tests: database name must end in _test' in result.stdout + result.stderr


def test_test_runner_accepts_dedicated_database_collection():
    env = dict(os.environ, TEST_DATABASE_URL='sqlite:///./test.db')
    result = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', '-q', 'tests/test_auth.py'], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'test_registration_forces_customer_and_authenticates' in result.stdout
