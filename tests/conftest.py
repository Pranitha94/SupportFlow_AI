import os
from sqlalchemy.engine import make_url

# These fixtures DROP tables. Refuse demo/production databases before importing
# backend.db or collecting tests. PostgreSQL requires an explicitly named _test DB.
test_url = os.environ.get('TEST_DATABASE_URL', 'sqlite:///./test.db')
parsed = make_url(test_url)
if parsed.get_backend_name() == 'sqlite':
    if parsed.database not in (':memory:', './test.db'):
        raise RuntimeError('Refusing destructive tests: SQLite must use ./test.db or :memory:')
elif not parsed.database or not parsed.database.endswith('_test'):
    raise RuntimeError('Refusing destructive tests: database name must end in _test')
os.environ['DEMO_MODE']='true'
os.environ['DATABASE_URL']=test_url
import pytest
from backend.db import Base,engine
from backend.security import attempts
@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine); attempts.clear()
    yield
    Base.metadata.drop_all(engine)
