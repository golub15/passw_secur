import asyncio
import os
import platform
from pathlib import Path

from cachetools.func import lru_cache

from app.settings import Settings

appdata_path = os.path.join(Path.home(), '.' + __package__)

settings = Settings(
    _env_file="../.env",
    _env_file_encoding="utf-8",
)

__version__ = '0.0.1'


if platform.system() == 'Windows':
    pass
    # asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
else:
    try:
        import uvloop
    except ImportError:
        uvloop = None
    else:
        asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
