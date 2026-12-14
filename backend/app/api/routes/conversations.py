
from datetime import datetime, timezone

from bson import ObjectId
from app.core.security import get_current_user
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from app.database.connection import (
    get_datasets_collection,
    get_conversations_collection
)

from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationResponse,
    ConversationMessageCreate,
    ConversationChatResponse,
    ConversationMessageRequest,
    ConversationListResponse
)

from app.services.conversation_service import (
    create_conversation,
    get_conversation,
    save_conversation_message
)

from app.core.storage import get_dataset_file_path
from app.services.data_reader import read_dataset
from app.services.analytics_planner import plan_analytics
from app.services.analytics_engine import execute_analytics


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


# Helper: Format values for readable responses
def format_value(value):
    """Format analytics values for readable responses."""

    if value is None:
        return "Not available"

    if isinstance(value, bool):
        return str(value)

    if isinstance(value, int):
        return f"{value:,}"

    if isinstance(value, float):
        return f"{value:,.3f}".rstrip("0").rstrip(".")

    return str(value)


# POST: Create a new conversation
@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_new_conversation(
    request: ConversationCreateRequest,
    datasets=Depends(get_datasets_collection),
    conversations=Depends(get_conversations_collection),
    current_user=Depends(get_current_user)
):

    # 1. Validate dataset ID
    if not ObjectId.is_valid(request.dataset_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID"
        )

    # 2. Verify that the dataset exists
    dataset = await datasets.find_one(
        {"_id": ObjectId(request.dataset_id),
         "user_id":str(current_user["_id"])}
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
        question=request.question,
        user_id=str(current_user["_id"])
    )

    return conversation


# GET: List conversation history
@router.get(
    "",
    response_model=ConversationListResponse
)
async def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    conversations=Depends(get_conversations_collection),
    current_user=Depends(get_current_user)
):

    cursor = (
        conversations
        .find({"user_id":str(current_user["_id"])})
        .sort("updated_at", -1)
        .limit(limit)
    )

    conversation_items = []

    async for conversation in cursor:
        conversation_items.append({
            "conversation_id": str(conversation["_id"]),
            "dataset_id": conversation.get("dataset_id", ""),
            "dataset_name": conversation.get("dataset_name", ""),
            "messages": conversation.get("messages", []),
            "created_at": conversation.get("created_at"),
            "updated_at": conversation.get("updated_at")
        })

    return {
        "total": len(conversation_items),
        "conversations": conversation_items
    }


# GET: Retrieve conversation history
@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse
)
async def retrieve_conversation(
    conversation_id: str,
    conversations=Depends(get_conversations_collection),
    current_user=Depends(get_current_user)
):

    try:
        conversation = await get_conversation(
            conversations_collection=conversations,
            conversation_id=conversation_id,
            user_id=str(current_user["_id"])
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
    conversations=Depends(get_conversations_collection),
    current_user=Depends(get_current_user)
):

    try:
        conversation = await save_conversation_message(
            conversations_collection=conversations,
            conversation_id=conversation_id,
            role=request.role,
            content=request.content,
            user_id=str(current_user["_id"])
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
    "/{conversation_id}/chat",
    response_model=ConversationChatResponse
)
async def send_conversation_message(
    conversation_id: str,
    request: ConversationMessageRequest,
    conversations_collection=Depends(get_conversations_collection),
    datasets_collection=Depends(get_datasets_collection),
    current_user=Depends(get_current_user)
):

    # 1. Validate conversation ID
    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    # 2. Retrieve conversation
    conversation = await conversations_collection.find_one(
        {"_id": ObjectId(conversation_id),
         "user_id":str(current_user["_id"])}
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
        {"_id": ObjectId(dataset_id),
         "user_id": str(current_user["_id"])}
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

        initial_question_pending = (
            bool(previous_messages)
            and previous_messages[-1].get("role") == "user"
            and previous_messages[-1].get("content") == request.question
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

            # Avoid saving the initial question twice.
            messages_to_append = (
                [assistant_message]
                if initial_question_pending
                else [user_message, assistant_message]
            )

            await conversations_collection.update_one(
                {"_id": ObjectId(conversation_id),
                 "user_id":str(current_user["_id"])},
                {
                    "$push": {
                        "messages": {
                            "$each": messages_to_append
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
                "messages": previous_messages + messages_to_append
            }

        # 9. Execute validated analytics request
        analytics_request = planning_result["request"]

        analytics_result = execute_analytics(
            dataframe,
            analytics_request
        )

        result = analytics_result["result"]
        explanation = analytics_result["explanation"]

        # 10. Create a user-friendly assistant response

        # CASE 1: Top N most frequent values
        if isinstance(result, dict) and isinstance(
            result.get("top_values"), list
        ):

            top_values = result["top_values"]

            if top_values:
                formatted_values = "\n".join(
                    f"- {item['value'] if item['value'] is not None else 'Missing values'}: "
                    f"{format_value(item['count'])} records"
                    for item in top_values
                )

                assistant_content = (
                    f"Here are the most common values in the "
                    f"'{result.get('column', 'selected')}' column:\n\n"
                    f"{formatted_values}"
                )

            else:
                assistant_content = (
                    "No values were found in this column."
                )

        # CASE 2: Dataset overview
        elif isinstance(result, dict) and (
            "total_rows" in result
            and "total_columns" in result
            and "numeric_columns" in result
            and "categorical_columns" in result
        ):

            numeric_columns = result["numeric_columns"]
            categorical_columns = result["categorical_columns"]

            numeric_text = ", ".join(numeric_columns) or "None"
            categorical_text = ", ".join(categorical_columns) or "None"

            assistant_content = (
                f"This dataset contains "
                f"{format_value(result['total_rows'])} rows "
                f"and {format_value(result['total_columns'])} columns.\n\n"
                f"It has {len(numeric_columns)} numerical columns "
                f"and {len(categorical_columns)} categorical columns.\n\n"
                f"Numerical columns: {numeric_text}.\n\n"
                f"Categorical columns: {categorical_text}.\n\n"
                f"Missing values: "
                f"{format_value(result['missing_values'])}.\n"
                f"Duplicate rows: "
                f"{format_value(result['duplicate_rows'])}."
            )

        # CASE 3: Count rows
        elif isinstance(result, dict) and "row_count" in result:

            assistant_content = (
                f"The dataset contains "
                f"{format_value(result['row_count'])} rows."
            )

        # CASE 4: Count missing values
        elif isinstance(result, dict) and "missing_count" in result:

            column = result.get("column", "selected")
            missing_count = result["missing_count"]

            assistant_content = (
                f"The '{column}' column contains "
                f"{format_value(missing_count)} missing values."
            )

        # CASE 5: Group by
        elif isinstance(result, dict) and isinstance(
            result.get("groups"), list
        ):

            groups = result["groups"]

            aggregation = result.get(
                "aggregation",
                "aggregation"
            )

            aggregation_column = result.get(
                "aggregation_column",
                "selected column"
            )

            group_column = result.get(
                "group_column",
                "selected column"
            )

            if groups:
                formatted_groups = "\n".join(
                    f"- {item['group'] if item['group'] is not None else 'Missing values'}: "
                    f"{format_value(item['value'])}"
                    for item in groups
                )

                assistant_content = (
                    f"Here is the {aggregation} of "
                    f"'{aggregation_column}', grouped by "
                    f"'{group_column}':\n\n"
                    f"{formatted_groups}"
                )

            else:
                assistant_content = (
                    f"No groups were found for the "
                    f"'{group_column}' column."
                )

        # CASE 6: Aggregate a column
        elif isinstance(result, dict) and (
            "aggregation" in result and "value" in result
        ):

            column = result.get("column", "selected")
            aggregation = result["aggregation"]
            value = format_value(result["value"])

            if aggregation == "nunique":
                assistant_content = (
                    f"There are {value} unique values "
                    f"in the '{column}' column."
                )

            elif aggregation == "count":
                assistant_content = (
                    f"The '{column}' column contains "
                    f"{value} non-missing values."
                )

            else:
                assistant_content = (
                    f"The {aggregation} of the "
                    f"'{column}' column is {value}."
                )

        # CASE 7: Correlation result
        elif isinstance(result, dict) and (
            "pearson_correlation" in result
        ):

            correlation = result["pearson_correlation"]

            if correlation is None:
                assistant_content = (
                    "I couldn't calculate the correlation "
                    "for these columns. The data may not contain "
                    "enough valid values."
                )

            else:
                if correlation > 0:
                    relationship = "positive"
                elif correlation < 0:
                    relationship = "negative"
                else:
                    relationship = "no linear"

                assistant_content = (
                    f"The Pearson correlation between "
                    f"'{result['first_column']}' and "
                    f"'{result['second_column']}' is "
                    f"{correlation:.3f}.\n\n"
                    f"This indicates a {relationship} relationship."
                )

        # CASE 8: Default response
        else:
            assistant_content = explanation

        # 11. Create assistant message
        assistant_message = {
            "role": "assistant",
            "content": assistant_content,
            "timestamp": datetime.now(timezone.utc)
        }

        # Avoid saving the initial question twice.
        messages_to_append = (
            [assistant_message]
            if initial_question_pending
            else [user_message, assistant_message]
        )

        # 12. Save messages
        await conversations_collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$push": {
                    "messages": {
                        "$each": messages_to_append
                    }
                },
                "$set": {
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )

        # 13. Return response
        return {
            "conversation_id": conversation_id,
            "dataset_id": dataset_id,
            "dataset_name": dataset["name"],
            "status": "ready",
            "operation": analytics_request.operation,
            "result": result,
            "explanation": explanation,
            "messages": previous_messages + messages_to_append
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
