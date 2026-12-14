
from pydantic import BaseModel, Field


class GoogleAuthRequest(BaseModel):
    credential: str = Field(min_length=1)


class AuthenticatedUser(BaseModel):
    id: str
    email: str
    name: str
    picture: str | None = None


class GoogleAuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthenticatedUser
