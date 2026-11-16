
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import datasets as dataset_routes


# Create a test client
client = TestClient(app)


# Reset temporary dataset storage before every test
@pytest.fixture(autouse=True)
def reset_datasets(monkeypatch):
    test_data = [
        {
            "id": 1,
            "name": "sales_data.csv",
            "description": "Annual sales dataset"
        },
        {
            "id": 2,
            "name": "customers.xlsx",
            "description": "Customer information"
        }
    ]

    monkeypatch.setattr(
        dataset_routes,
        "datasets",
        test_data
    )


# Test 1: Root endpoint
def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Backend is running"


# Test 2: Health endpoint
def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# Test 3: Retrieve all datasets
def test_get_datasets():
    response = client.get("/datasets")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["datasets"]) == 2


# Test 4: Retrieve one dataset
def test_get_single_dataset():
    response = client.get("/datasets/1")

    assert response.status_code == 200
    assert response.json()["name"] == "sales_data.csv"


# Test 5: Dataset not found
def test_dataset_not_found():
    response = client.get("/datasets/99")

    assert response.status_code == 404
    assert response.json()["detail"] == "Dataset not found"


# Test 6: Create a dataset
def test_create_dataset():
    payload = {
        "name": "marketing_data.csv",
        "description": "Marketing campaign performance"
    }

    response = client.post("/datasets", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "marketing_data.csv"
    assert data["id"] == 3


# Test 7: Invalid dataset name
def test_invalid_dataset():
    payload = {
        "name": "",
        "description": "Invalid dataset"
    }

    response = client.post("/datasets", json=payload)

    assert response.status_code == 422
