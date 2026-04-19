from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ACCESS_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_EXPIRE_DAYS: int = 7
    REDIS_URL: str = "redis://localhost:6379/0"

    model_config = {"env_file": ".env"}


settings = Settings()
