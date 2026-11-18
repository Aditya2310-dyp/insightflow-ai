
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.datasets import router as dataset_router
from app.api.routes.uploads import router as upload_router
from app.database.connection import client
from app.api.routes.conversations import router as conversation_router

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup: verify MongoDB connection
    await client.admin.command("ping")

    print("Successfully connected to MongoDB Atlas!")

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

app.include_router(dataset_router)
app.include_router(upload_router)
app.include_router(conversation_router)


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
