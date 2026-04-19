from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    RABBITMQ_URL: str = "amqp://guest:guest@localhost/"
    REDIS_URL: str = "redis://localhost:6379/1"
    JWT_SECRET: str = ""

    model_config = {"env_file": ".env"}


settings = Settings()
