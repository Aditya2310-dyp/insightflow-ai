
from bson import ObjectId
import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.database.connection import get_users_collection


bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    )
):
    """
    Validate the application's JWT and retrieve the authenticated
    user from MongoDB.
    """

    unauthorized_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 1. Ensure the Authorization header exists
    if credentials is None:
        raise unauthorized_exception

    # 2. Decode and validate the JWT
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id or not ObjectId.is_valid(user_id):
            raise unauthorized_exception

    except jwt.InvalidTokenError:
        raise unauthorized_exception

    # 3. Retrieve the user from MongoDB
    users_collection = get_users_collection()

    user = await users_collection.find_one(
        {"_id": ObjectId(user_id)}
    )

    if user is None:
        raise unauthorized_exception

    # 4. Return the authenticated user
    return user
