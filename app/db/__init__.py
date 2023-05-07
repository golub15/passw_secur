import logging
from tortoise import Tortoise
from app.db.models import *

all_models = ["app.db"]
#__models__ = [AccountRecord, User, AccountGroup]


async def run_orm():
    await Tortoise.init(db_url="sqlite://5.db",
                        modules={"models": all_models})

    # await Tortoise.init(config={
    #     "connections": {
    #         "default": {
    #             "engine": "tortoise.backends.asyncpg",
    #             "credentials": {
    #                 "database": "passw_bot",
    #                 "host": "bli3lab.tech",
    #                 "password": "root",
    #                 "port": 5432,
    #                 "user": "root",
    #             }
    #         }
    #     },
    #     "apps": {
    #         "models": {
    #             "models": all_models,
    #             "default_connection": "default",
    #         }
    #     },
    # })
    await Tortoise.generate_schemas()


async def close_orm() -> None:
    await Tortoise.close_connections()
    logging.info("Tortoise-ORM shutdown")
