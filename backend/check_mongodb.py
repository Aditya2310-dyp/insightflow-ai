
import asyncio

from app.database.connection import client


async def test_connection():
    try:
        print("Checking MongoDB connection...")

        result = await client.admin.command("ping")
        print("PING SUCCESS:", result)

        print("Checking database write...")

        collection = client.get_database(
            "insightflow_db"
        ).get_collection("connection_test")

        result = await collection.insert_one({
            "message": "MongoDB connection test"
        })

        print("WRITE SUCCESS:", result.inserted_id)

        await collection.delete_one({
            "_id": result.inserted_id
        })

        print("DELETE SUCCESS: Test document removed")

    except Exception as error:
        print("CONNECTION FAILED:")
        print(type(error).__name__)
        print(str(error))

    finally:
        await client.close()


asyncio.run(test_connection())
