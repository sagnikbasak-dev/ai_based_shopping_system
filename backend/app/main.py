import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import BASE_DIR, get_settings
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

FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    init_db()
    if settings.AUTO_SEED and not os.environ.get("PYTEST_CURRENT_TEST"):
        from seed import seed_database

        seed_database()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="AI-Based Shopping System REST API aligned with SRS v1.0 & Level 0/1/2 DFDs.",
        lifespan=lifespan,
    )

    allow_all = "*" in settings.CORS_ORIGINS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if allow_all else settings.CORS_ORIGINS,
        allow_credentials=not allow_all,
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

    # Serve built React SPA when frontend/dist exists (single-origin production deploy)
    if FRONTEND_DIST.is_dir() and (FRONTEND_DIST / "index.html").is_file():
        assets_dir = FRONTEND_DIST / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        dist_root = FRONTEND_DIST.resolve()

        @app.get("/", include_in_schema=False)
        def serve_spa_root():
            return FileResponse(dist_root / "index.html")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str):
            if full_path.startswith("api/") or full_path in ("health", "docs", "redoc", "openapi.json"):
                raise HTTPException(status_code=404, detail="Not Found")
            candidate = (dist_root / full_path).resolve()
            if str(candidate).startswith(str(dist_root)) and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(dist_root / "index.html")

    return app


app = create_app()
