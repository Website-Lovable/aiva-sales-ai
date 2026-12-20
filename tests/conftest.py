import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.security import hash_password


@pytest.fixture
def client(tmp_path):
    app = create_app(Settings(database_url='sqlite:///' + str(tmp_path / 'test.db'),
                               password_hash=hash_password('test-password-123'), secure_cookie=False))
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin(client):
    r = client.post('/api/login', json={'username': 'admin', 'password': 'test-password-123'})
    assert r.status_code == 200
    client.headers['x-csrf-token'] = r.json()['csrf']
    return client
