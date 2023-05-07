import logging
from tortoise import Tortoise
from app.db.models import *
from app import settings

all_models = ["app.db"]


async def run_orm():
    if settings.DB_PROTOCOL == "sqlite":
        connections = f"{settings.DB_PROTOCOL}://{settings.DB_SQLITE_DIR}"
    else:
        connections = f"{settings.DB_PROTOCOL}://{settings.DB_USERNAME}:{settings.DB_PASSWORD}" \
                      f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    await Tortoise.init(db_url=connections,
                        modules={"models": all_models})

    await Tortoise.generate_schemas()


async def close_orm() -> None:
    await Tortoise.close_connections()
    logging.info("Tortoise-ORM shutdown")
