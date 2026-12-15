
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.datasets import router as dataset_router
from app.api.routes.uploads import router as upload_router
from app.api.routes.conversations import router as conversation_router
from app.api.routes.auth import router as auth_router
from app.api.routes.visualizations import router as visualization_router

from app.database.connection import (
    client,
    get_users_collection,
)

from app.api.routes.reports import router as reports_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup: verify MongoDB connection
    await client.admin.command("ping")

    print("Successfully connected to MongoDB Atlas!")

    users = get_users_collection()

    # Email sign-up users have no google_sub, so the index must
    # only apply to users who have one.
    existing = await users.index_information()
    old_index = existing.get("google_sub_1")

    if old_index and "partialFilterExpression" not in old_index:
        await users.drop_index("google_sub_1")

    await users.create_index(
        "google_sub",
        unique=True,
        partialFilterExpression={"google_sub": {"$type": "string"}}
    )

    await users.create_index(
        "email",
        unique=True,
        name="password_email_unique",
        partialFilterExpression={"password_hash": {"$type": "string"}}
    )

    print("User indexes created")

    print("Google authentication index created")

    yield

    # Shutdown: close MongoDB connection
    await client.close()

    print("MongoDB connection closed.")


app = FastAPI(
    title="InsightFlow AI",
    description="AI-powered Data Analytics Platform",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dataset_router)
app.include_router(upload_router)
app.include_router(conversation_router)
app.include_router(auth_router)
app.include_router(visualization_router)
app.include_router(reports_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to InsightFlow AI!",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "InsightFlow AI Backend"
    }
