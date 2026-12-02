from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router
from app.routers.cart import router as cart_router
from app.routers.chat import router as chat_router
from app.routers.health import router as health_router
from app.routers.orders import router as orders_router
from app.routers.payments_tracking import router as payments_tracking_router
from app.routers.products import router as products_router
from app.routers.recommendations import router as recommendations_router
from app.routers.search import router as search_router
from app.routers.seller_dashboard import router as seller_dashboard_router
from app.routers.users import router as users_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.3.0-phase3",
        description="AI-Based Shopping System REST API aligned with SRS v1.0 & Level 0/1/2 DFDs.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(products_router)
    app.include_router(search_router)
    app.include_router(recommendations_router)
    app.include_router(chat_router)
    app.include_router(cart_router)
    app.include_router(orders_router)
    app.include_router(payments_tracking_router)
    app.include_router(seller_dashboard_router)
    app.include_router(admin_router)
    return app


app = create_app()
