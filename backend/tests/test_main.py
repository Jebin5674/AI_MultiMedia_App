from app.main import app
from fastapi.testclient import TestClient

def test_main_cors_and_startup():
    client = TestClient(app)
    # This triggers the CORS middleware lines
    response = client.options("/api/chat", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    })
    assert response.status_code == 200
    assert "access-control-allow-origin" in response.headers
    
def test_main_startup_and_cors():
    client = TestClient(app)
    # Trigger CORS preflight logic
    response = client.options("/api/chat", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    })
    assert response.status_code == 200

def test_startup_and_docs():
    client = TestClient(app)
    # This hits the 'app = FastAPI()' and startup lines
    response = client.get("/docs")
    assert response.status_code == 200
