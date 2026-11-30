from fastapi.testclient import TestClient
from backend.app import app, init_db

init_db()
client = TestClient(app)

def test_health():
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_chat_help():
    response = client.post('/api/chat', json={'message': 'help'})
    assert response.status_code == 200
    assert 'can' in response.json()['reply'].lower()

def test_task_create_and_list():
    response = client.post('/api/tasks', json={'title': 'Test task'})
    assert response.status_code == 200
    assert response.json()['title'] == 'Test task'
    assert any(t['title'] == 'Test task' for t in client.get('/api/tasks').json()['items'])
