from fastapi.testclient import TestClient
from backend.main import app
client = TestClient(app)

def test_registration_forces_customer_and_authenticates():
    response = client.post('/api/auth/register', json={'name':'Synthetic One','email':'one@example.test','password':'LocalDemo!123','role':'admin'})
    assert response.status_code == 201
    data = response.json()
    assert data['user']['role'] == 'customer'
    assert client.get('/api/auth/me', headers={'Authorization':'Bearer '+data['access_token']}).json()['email'] == 'one@example.test'
