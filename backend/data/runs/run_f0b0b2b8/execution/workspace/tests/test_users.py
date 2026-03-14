from fastapi.testclient import TestClient
from main import app


def test_read_user():
    client = TestClient(app)
    response = client.get('/users/1')
    assert response.status_code == 200
    assert 'user_id' in response.json()
