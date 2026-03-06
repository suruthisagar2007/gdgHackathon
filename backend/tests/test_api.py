"""Tests for backend services."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import Base, get_db

# In-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def test_health_check():
    """Test API health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_user():
    """Test user registration."""
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123",
            "full_name": "Test User"
        }
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_login():
    """Test user login."""
    # Register first
    client.post(
        "/api/auth/register",
        json={
            "email": "login@example.com",
            "username": "loginuser",
            "password": "loginpass123",
            "full_name": "Login User"
        }
    )
    
    # Then login
    response = client.post(
        "/api/auth/login",
        json={
            "username": "loginuser",
            "password": "loginpass123"
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_list_nodes():
    """Test listing nodes."""
    response = client.get("/api/nodes/")
    assert response.status_code == 200


def test_create_node():
    """Test creating a node."""
    response = client.post(
        "/api/nodes/",
        json={
            "id": "test_node_001",
            "node_type": "junction",
            "latitude": 9.94,
            "longitude": 77.73,
            "name": "Test Node"
        }
    )
    assert response.status_code == 200
    assert response.json()["id"] == "test_node_001"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
