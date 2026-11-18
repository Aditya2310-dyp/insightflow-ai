from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument


async def create_conversation(
    conversations_collection,
    dataset_id: str,
    dataset_name: str,
    question: str
) -> dict:
    """
    Create a conversation and save its first user message.
    """

    now = datetime.now(timezone.utc)

    conversation = {
        "dataset_id": dataset_id,
        "dataset_name": dataset_name,
        "messages": [
            {
                "role": "user",
                "content": question,
                "timestamp": now
            }
        ],
        "created_at": now,
        "updated_at": now
    }

    result = await conversations_collection.insert_one(
        conversation
    )

    conversation["conversation_id"] = str(
        result.inserted_id
    )

    return conversation


async def get_conversation(
    conversations_collection,
    conversation_id: str
) -> dict | None:
    """
    Retrieve a conversation using its MongoDB ID.
    """

    if not ObjectId.is_valid(conversation_id):
        raise ValueError("Invalid conversation ID")

    conversation = await conversations_collection.find_one(
        {"_id": ObjectId(conversation_id)}
    )

    if conversation is None:
        return None

    conversation["conversation_id"] = str(
        conversation.pop("_id")
    )

    return conversation


async def save_conversation_message(
    conversations_collection,
    conversation_id: str,
    role: str,
    content: str
) -> dict:
    """
    Append a message to an existing conversation.
    """

    if not ObjectId.is_valid(conversation_id):
        raise ValueError("Invalid conversation ID")

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role")

    now = datetime.now(timezone.utc)

    message = {
        "role": role,
        "content": content,
        "timestamp": now
    }

    conversation = await conversations_collection.find_one_and_update(
        {"_id": ObjectId(conversation_id)},
        {
            "$push": {"messages": message},
            "$set": {"updated_at": now}
        },
        return_document=ReturnDocument.AFTER
    )

    if conversation is None:
        return None

    conversation["conversation_id"] = str(
        conversation.pop("_id")
    )

    return conversation