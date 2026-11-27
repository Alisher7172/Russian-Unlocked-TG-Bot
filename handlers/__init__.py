from .start import router as start_router
from .coming_soon import router as coming_soon_router
from .profile import router as profile_router
from .quiz import router as quiz_router
from .admin import admin_router

__all__ = [
    "start_router",
    "coming_soon_router",
    "profile_router",
    "quiz_router",
    "admin_router"
]
