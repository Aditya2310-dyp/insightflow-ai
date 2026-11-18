from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from datetime import datetime,timezone 

from bson import ObjectId

from app.database.connection import (
    get_datasets_collection,
    get_conversations_collection
)

from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationResponse,
    ConversationMessageCreate,
    ConversationChatResponse,
    ConversationMessageRequest
)

from app.services.conversation_service import (
    create_conversation,
    get_conversation,
    save_conversation_message
)

import json

from app.core.storage import get_dataset_file_path

from app.services.data_reader import read_dataset

from app.services.analytics_planner import plan_analytics

from app.services.analytics_engine import execute_analytics


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


# POST: Create a new conversation
@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_new_conversation(
    request: ConversationCreateRequest,
    datasets=Depends(get_datasets_collection),
    conversations=Depends(get_conversations_collection)
):

    # 1. Validate dataset ID
    if not ObjectId.is_valid(request.dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Verify that the dataset exists
    dataset = await datasets.find_one(
        {"_id": ObjectId(request.dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 3. Create conversation
    conversation = await create_conversation(
        conversations_collection=conversations,
        dataset_id=request.dataset_id,
        dataset_name=dataset["name"],
        question=request.question
    )

    return conversation


# GET: Retrieve conversation history
@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse
)
async def retrieve_conversation(
    conversation_id: str,
    conversations=Depends(get_conversations_collection)
):

    try:
        conversation = await get_conversation(
            conversations_collection=conversations,
            conversation_id=conversation_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


# POST: Save a message to an existing conversation
@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationResponse
)
async def add_conversation_message(
    conversation_id: str,
    request: ConversationMessageCreate,
    conversations=Depends(get_conversations_collection)
):

    try:
        conversation = await save_conversation_message(
            conversations_collection=conversations,
            conversation_id=conversation_id,
            role=request.role,
            content=request.content
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation

# POST: Send a message in an existing conversation
@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationChatResponse
)
async def send_conversation_message(
    conversation_id: str,
    request: ConversationMessageRequest,
    conversations_collection=Depends(get_conversations_collection),
    datasets_collection=Depends(get_datasets_collection)
):

    # 1. Validate conversation ID
    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    # 2. Retrieve conversation
    conversation = await conversations_collection.find_one(
        {"_id": ObjectId(conversation_id)}
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # 3. Retrieve associated dataset
    dataset_id = conversation["dataset_id"]

    if not ObjectId.is_valid(dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID in conversation"
        )

    dataset = await datasets_collection.find_one(
        {"_id": ObjectId(dataset_id)}
    )

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Associated dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="Dataset has no uploaded file"
        )

    file_path = get_dataset_file_path(storage_filename)

    try:

        # 4. Read dataset
        dataframe = read_dataset(file_path)

        # 5. Get previous conversation history
        previous_messages = conversation.get(
            "messages",
            []
        )

        # 6. Generate analytics plan using conversation history
        planning_result = await plan_analytics(
            question=request.question,
            dataframe=dataframe,
            conversation_history=previous_messages
        )

        # 7. Create user message
        user_message = {
            "role": "user",
            "content": request.question,
            "timestamp": datetime.now(timezone.utc)
        }

        # 8. Handle clarification
        if planning_result["status"] == "clarification":

            clarification = planning_result[
                "clarification_question"
            ]

            assistant_message = {
                "role": "assistant",
                "content": clarification,
                "timestamp": datetime.now(timezone.utc)
            }

            await conversations_collection.update_one(
                {"_id": ObjectId(conversation_id)},
                {
                    "$push": {
                        "messages": {
                            "$each": [
                                user_message,
                                assistant_message
                            ]
                        }
                    },
                    "$set": {
                        "updated_at": datetime.now(timezone.utc)
                    }
                }
            )

            return {
                "conversation_id": conversation_id,
                "dataset_id": dataset_id,
                "dataset_name": dataset["name"],
                "status": "clarification",
                "clarification_question": clarification,
                "messages": previous_messages + [
                    user_message,
                    assistant_message
                ]
            }

        # 9. Execute validated analytics request
        analytics_request = planning_result["request"]

        analytics_result = execute_analytics(
            dataframe,
            analytics_request
        )

        result = analytics_result["result"]
        explanation = analytics_result["explanation"]

        # 10. Store result and explanation in conversation history
        assistant_content = (
            f"{explanation}\n"
            f"Verified result: {json.dumps(result, default=str)}"
        )

        assistant_message = {
            "role": "assistant",
            "content": assistant_content,
            "timestamp": datetime.now(timezone.utc)
        }

        # 11. Save both messages
        await conversations_collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$push": {
                    "messages": {
                        "$each": [
                            user_message,
                            assistant_message
                        ]
                    }
                },
                "$set": {
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )

        # 12. Return verified result
        return {
            "conversation_id": conversation_id,
            "dataset_id": dataset_id,
            "dataset_name": dataset["name"],
            "status": "ready",
            "operation": analytics_request.operation,
            "result": result,
            "explanation": explanation,
            "messages": previous_messages + [
                user_message,
                assistant_message
            ]
        }

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail="Dataset file not found"
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Conversational analytics service failed"
        )