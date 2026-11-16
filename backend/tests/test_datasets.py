
from bson import ObjectId


# -----------------------------
# BASIC API TESTS
# -----------------------------

def test_home(api_client):
    response = api_client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Backend is running"


def test_health(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# -----------------------------
# GET DATASETS TESTS
# -----------------------------

def test_get_datasets(api_client, test_database):

    test_database.insert_many([
        {
            "name": "sales_data.csv",
            "description": "Annual sales dataset"
        },
        {
            "name": "customers.xlsx",
            "description": "Customer information"
        }
    ])

    response = api_client.get("/datasets")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["datasets"]) == 2


def test_get_single_dataset(api_client, test_database):

    result = test_database.insert_one({
        "name": "sales_data.csv",
        "description": "Annual sales dataset"
    })

    dataset_id = str(result.inserted_id)

    response = api_client.get(f"/datasets/{dataset_id}")

    assert response.status_code == 200
    assert response.json()["id"] == dataset_id
    assert response.json()["name"] == "sales_data.csv"


def test_dataset_not_found(api_client, test_database):

    nonexistent_id = str(ObjectId())

    response = api_client.get(f"/datasets/{nonexistent_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Dataset not found"


# -----------------------------
# POST DATASET TESTS
# -----------------------------

def test_create_dataset(api_client, test_database):

    payload = {
        "name": "marketing_data.csv",
        "description": "Marketing campaign performance"
    }

    response = api_client.post("/datasets", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "marketing_data.csv"
    assert data["description"] == "Marketing campaign performance"
    assert ObjectId.is_valid(data["id"])


def test_invalid_dataset(api_client, test_database):

    payload = {
        "name": "",
        "description": "Invalid dataset"
    }

    response = api_client.post("/datasets", json=payload)

    assert response.status_code == 422


# -----------------------------
# PUT DATASET TEST
# -----------------------------

def test_update_dataset(api_client, test_database):

    result = test_database.insert_one({
        "name": "old_name.csv",
        "description": "Old description"
    })

    dataset_id = str(result.inserted_id)

    payload = {
        "name": "new_name.csv",
        "description": "Updated description"
    }

    response = api_client.put(
        f"/datasets/{dataset_id}",
        json=payload
    )

    assert response.status_code == 200
    assert response.json()["name"] == "new_name.csv"
    assert response.json()["description"] == "Updated description"


# -----------------------------
# PATCH DATASET TEST
# -----------------------------

def test_patch_dataset(api_client, test_database):

    result = test_database.insert_one({
        "name": "sales_data.csv",
        "description": "Old description"
    })

    dataset_id = str(result.inserted_id)

    payload = {
        "description": "Updated using PATCH"
    }

    response = api_client.patch(
        f"/datasets/{dataset_id}",
        json=payload
    )

    assert response.status_code == 200
    assert response.json()["name"] == "sales_data.csv"
    assert response.json()["description"] == "Updated using PATCH"


# -----------------------------
# DELETE DATASET TEST
# -----------------------------

def test_delete_dataset(api_client, test_database):

    result = test_database.insert_one({
        "name": "temporary.csv",
        "description": "Temporary test dataset"
    })

    dataset_id = str(result.inserted_id)

    response = api_client.delete(f"/datasets/{dataset_id}")

    assert response.status_code == 200
    assert response.json()["message"] == "Dataset deleted successfully"

    deleted_document = test_database.find_one({
        "_id": result.inserted_id
    })

    assert deleted_document is None
