from pydantic import BaseSettings


class Settings(BaseSettings):
    TOKEN: str
    USE_WEBHOOK: bool = False
    DB_PROTOCOL: str = "sqlite"  # sqlite / postgresql / mysql

    USE_REDIS: bool = False
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""

    DB_USERNAME: str = "root"  # если используется sqlite, то не нужно
    DB_PASSWORD: str = "root"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "postgres"

    DB_SQLITE_DIR: str = "bot.db"
