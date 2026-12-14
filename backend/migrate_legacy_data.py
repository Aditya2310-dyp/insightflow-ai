
import asyncio

from app.database.connection import (
    client,
    get_users_collection,
    get_datasets_collection,
    get_conversations_collection
)


async def migrate():
    email = input("Enter your Google sign-in email: ").strip().lower()

    if not email:
        print("Email cannot be empty.")
        return

    users = get_users_collection()
    datasets = get_datasets_collection()
    conversations = get_conversations_collection()

    user = await users.find_one({"email": email})

    if not user:
        print("No registered Google account found for this email.")
        return

    user_id = str(user["_id"])

    print(f"\nAccount found: {user.get('name', 'User')}")
    print("Starting migration...")

    # Assign previously unowned datasets to this account.
    dataset_result = await datasets.update_many(
        {
            "$or": [
                {"user_id": {"$exists": False}},
                {"user_id": None}
            ]
        },
        {
            "$set": {"user_id": user_id}
        }
    )

    # Get IDs of datasets belonging to this account.
    dataset_ids = await datasets.distinct(
        "_id",
        {"user_id": user_id}
    )

    dataset_id_strings = [str(dataset_id) for dataset_id in dataset_ids]

    # Assign conversations linked to those datasets.
    conversation_result = await conversations.update_many(
        {
            "dataset_id": {"$in": dataset_id_strings},
            "$or": [
                {"user_id": {"$exists": False}},
                {"user_id": None}
            ]
        },
        {
            "$set": {"user_id": user_id}
        }
    )

    print("\nMigration completed!")
    print(f"Datasets assigned: {dataset_result.modified_count}")
    print(f"Conversations assigned: {conversation_result.modified_count}")


if __name__ == "__main__":
    async def main():
        try:
            await migrate()
        finally:
            await client.close()

    asyncio.run(main())