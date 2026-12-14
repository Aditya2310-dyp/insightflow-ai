
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, HTTPException, status
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.database.connection import get_users_collection
from app.schemas.auth import (
    AuthenticatedUser,
    GoogleAuthRequest,
    GoogleAuthResponse,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/google",
    response_model=GoogleAuthResponse
)
async def google_login(request: GoogleAuthRequest):

    # 1. Verify the Google ID token
    try:
        google_user = id_token.verify_oauth2_token(
            request.credential,
            GoogleRequest(),
            settings.GOOGLE_CLIENT_ID
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google ID token"
        )

    # 2. Extract verified Google account information
    google_sub = google_user.get("sub")
    email = google_user.get("email")
    email_verified = google_user.get("email_verified", False)

    if not google_sub or not email or not email_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account information could not be verified"
        )

    name = google_user.get("name") or email.split("@")[0]
    picture = google_user.get("picture")

    # 3. Find or create the user in MongoDB
    users_collection = get_users_collection()
    now = datetime.now(timezone.utc)

    user_data = {
        "google_sub": google_sub,
        "email": email,
        "name": name,
        "picture": picture,
        "updated_at": now,
    }

    try:
        await users_collection.update_one(
            {"google_sub": google_sub},
            {
                "$set": user_data,
                "$setOnInsert": {
                    "created_at": now
                }
            },
            upsert=True
        )

        user = await users_collection.find_one(
            {"google_sub": google_sub}
        )

    except PyMongoError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save or retrieve user account"
        )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve authenticated user"
        )

    # 4. Generate our application's JWT
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = jwt.encode(
        {
            "sub": str(user["_id"]),
            "exp": expires_at,
            "iat": datetime.now(timezone.utc),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    # 5. Return the application token and user information
    return GoogleAuthResponse(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=AuthenticatedUser(
            id=str(user["_id"]),
            email=user["email"],
            name=user["name"],
            picture=user.get("picture")
        )
    )
