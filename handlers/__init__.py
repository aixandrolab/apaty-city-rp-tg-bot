from .about import router as about_router
from .callbacks import router as callbacks_router
from .help import router as help_router
from .inline import router as inline_router
from .start import router as start_router
from .test import router as test_router

routers = [
    start_router,
    test_router,
    about_router,
    help_router,
    inline_router,
    callbacks_router,
]
