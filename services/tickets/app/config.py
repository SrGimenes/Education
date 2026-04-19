from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    RABBITMQ_URL: str = "amqp://guest:guest@localhost/"
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ROOT_USER: str = "mdsadmin"
    MINIO_ROOT_PASSWORD: str = "mds_minio_2026"
    JWT_SECRET: str = ""

    model_config = {"env_file": ".env"}


settings = Settings()
