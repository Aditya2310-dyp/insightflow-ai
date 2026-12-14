from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    MONGODB_URI: str

    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    GOOGLE_CLIENT_ID:str

    JWT_SECRET_KEY:str
    JWT_ALGORITHM:str="HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES:int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()