import json

from groq import AsyncGroq

from app.core.config import settings


# Initialize Groq client
groq_client = AsyncGroq(
    api_key=settings.GROQ_API_KEY
)


SYSTEM_PROMPT = """
You are the analytics planning assistant for InsightFlow AI.

Your job is to understand a user's question about their dataset
and convert it into a structured analytics operation.

You must NEVER calculate statistics yourself.
Python will perform all calculations.

Available operations:

1. summary
   Use when the user asks for a general dataset overview.

2. count_rows
   Use when the user asks how many rows or records exist.

3. count_missing
   Use when the user asks for missing or null values in a column.

4. aggregate
   Use for sum, mean, median, minimum, maximum, count,
   or unique count of a column.

5. group_by
   Use when the user wants an aggregation grouped by another column.

6. top_n
   Use when the user asks for the most frequent values in a column.

7. correlation
   Use when the user asks about the relationship or correlation
   between two numerical columns.

Allowed aggregation values:
sum, mean, median, min, max, count, nunique

You will receive:
- The user's question
- The dataset's column names and data types

Rules:

- Use only columns that exist in the provided dataset.
- Never invent column names.
- If the requested column is unclear or missing, ask a clarification.
- If the user asks for an unsupported operation, ask for clarification.
- If the user does not specify a limit for top_n or group_by,
  use 5.
- For "average", use mean.
- For "most common", use top_n.
- For "number of unique values", use nunique.
- For "how many values", use count when appropriate.
- Correlation requires two different numerical columns.
- Do not generate Python code, SQL, or explanations of calculations.

Return ONLY valid JSON.

When the request is clear, use this format:

{
    "status": "ready",
    "operation": "aggregate",
    "column": "Salary",
    "group_by": null,
    "aggregation": "mean",
    "limit": 5,
    "clarification_question": null
}

When clarification is needed, use this format:

{
    "status": "clarification",
    "operation": null,
    "column": null,
    "group_by": null,
    "aggregation": null,
    "limit": 5,
    "clarification_question": "Which column do you want to analyze?"
}
"""


async def generate_analytics_plan(
    question: str,
    columns: list[dict],
    conversation_history: list[dict] | None = None
) -> dict:
    """
    Generate an analytics plan using the current question
    and previous conversation messages.
    """

    user_prompt = f"""
Dataset columns:

{json.dumps(columns, indent=2)}

Current user question:

{question}

Use the previous conversation to understand references
such as "it", "that column", "same calculation",
"show it department-wise", and similar follow-ups.

Only use columns from the provided dataset.
Return the appropriate JSON analytics plan.
"""

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Include recent conversation history
    if conversation_history:

        for message in conversation_history[-12:]:

            if message["role"] in {"user", "assistant"}:

                messages.append({
                    "role": message["role"],
                    "content": message["content"]
                })

    # Add the current question
    messages.append({
        "role": "user",
        "content": user_prompt
    })

    try:

        completion = await groq_client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            response_format={
                "type": "json_object"
            },
            temperature=0,
            max_completion_tokens=1000
        )

        response_text = (
            completion.choices[0].message.content
        )

        if not response_text:
            raise ValueError(
                "Groq returned an empty response"
            )

        return json.loads(response_text)

    except json.JSONDecodeError as error:

        raise ValueError(
            "Groq returned invalid JSON"
        ) from error