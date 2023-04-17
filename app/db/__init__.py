import logging
from tortoise import Tortoise

all_models = ["app.db.models"]


async def run_orm():
    await Tortoise.init(db_url="sqlite://1.db",
                        modules={"db": all_models})
    await Tortoise.generate_schemas()


async def close_orm() -> None:
    await Tortoise.close_connections()
    logging.info("Tortoise-ORM shutdown")
