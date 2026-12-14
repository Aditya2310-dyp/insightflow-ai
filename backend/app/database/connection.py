
from pymongo import AsyncMongoClient

from app.core.config import settings


# Create MongoDB client
client = AsyncMongoClient(settings.MONGODB_URI)

# Select database
database = client.get_database("insightflow_db")


# Datasets collection
datasets_collection = database.get_collection("datasets")


def get_datasets_collection():
    return datasets_collection


# Conversations collection
conversations_collection = database.get_collection("conversations")


def get_conversations_collection():
    return conversations_collection


# Users collection
users_collection = database.get_collection("users")


def get_users_collection():
    return users_collection


# Visualizations collection
visualizations_collection = database.get_collection("visualizations")


def get_visualizations_collection():
    return visualizations_collection


reports_collection = database.get_collection("reports")

def get_reports_collection():
    return reports_collection