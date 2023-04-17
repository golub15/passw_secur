import asyncio
import os
import platform
from pathlib import Path

appdata_path = os.path.join(Path.home(), '.' + __package__)

__version__ = '0.0.1'

if platform.system() == 'Windows':
    pass
    #asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
else:
    try:
        import uvloop
    except ImportError:
        uvloop = None
    else:
        asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
