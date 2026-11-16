
from fastapi import FastAPI

from app.api.routes.datasets import router as dataset_router


app = FastAPI(
    title="InsightFlow AI",
    description="AI-powered Data Analytics Platform",
    version="1.0.0"
)


# Register dataset routes
app.include_router(dataset_router)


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
