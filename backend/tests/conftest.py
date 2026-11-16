
import pytest

from pymongo import MongoClient
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.database.connection import (
    client as async_mongo_client,
    get_datasets_collection
)


# Keep one TestClient and one event loop
# throughout the entire testing session.
@pytest.fixture(scope="session")
def api_client():

    with TestClient(app) as test_client:
        yield test_client


# Use a separate MongoDB database for testing.
@pytest.fixture
def test_database(api_client):

    sync_client = MongoClient(settings.MONGODB_URI)

    test_db = sync_client.get_database(
        "insightflow_test_db"
    )

    test_collection = test_db.get_collection(
        "datasets"
    )

    # Clear previous test records
    test_collection.delete_many({})

    # Get the asynchronous collection
    async_test_collection = (
        async_mongo_client
        .get_database("insightflow_test_db")
        .get_collection("datasets")
    )

    # Override production database dependency
    app.dependency_overrides[get_datasets_collection] = (
        lambda: async_test_collection
    )

    try:
        yield test_collection

    finally:
        # Remove test records
        test_collection.delete_many({})

        # Restore original dependency
        app.dependency_overrides.pop(
            get_datasets_collection,
            None
        )

        sync_client.close()
