from pymongo import AsyncMongoClient

from app.core.config import settings


# Create MongoDB client
client = AsyncMongoClient(settings.MONGODB_URI)

# Select our database
database = client.get_database("insightflow_db")

# Select datasets collection
datasets_collection = database.get_collection("datasets")


def get_datasets_collection():
    return datasets_collection



conversations_collection = database.get_collection(
    "conversations"
)

def get_conversations_collection():
    return conversations_collection