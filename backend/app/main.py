from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import ConfigurationError, PyMongoError

from app.api.health import router as health_router
from app.api.stock import router as stock_router
from app.core.config import get_cors_origins
from app.database.database import (
    create_mongo_client,
    get_mongo_db_name,
)
from app.database.init_db import init_db
from app.routers.auth import router as auth_router
from app.routers.reports import router as reports_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    client = None
    try:
        client = create_mongo_client()
        client.admin.command("ping")
        db = client[get_mongo_db_name()]
        init_db(db)
        app.state.mongo_client = client
        app.state.mongo_db = db
    except (ConfigurationError, PyMongoError):
        if client is not None:
            client.close()
        raise RuntimeError(
            "Failed to connect to MongoDB during startup. "
            "Verify MONGODB_URI and Atlas network configuration."
        ) from None

    try:
        yield
    finally:
        app.state.mongo_db = None
        app.state.mongo_client = None
        if client is not None:
            client.close()


app = FastAPI(
    title="ASCENT API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_store_cache_header(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if (
        path.startswith("/auth")
        or path.startswith("/reports")
        or path.startswith("/stock/analyze")
    ):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(stock_router)
app.include_router(reports_router)
