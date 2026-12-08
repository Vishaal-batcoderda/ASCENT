from contextlib import asynccontextmanager
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import ConfigurationError, PyMongoError

from app.api.health import router as health_router
from app.api.stock import router as stock_router
from app.database.database import (
    REPORTS_COLLECTION,
    create_mongo_client,
    get_mongo_db_name,
)
from app.database.init_db import init_db
from app.routers.reports import router as reports_router


def _get_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    origins = [
        origin.strip()
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return origins or ["http://localhost:5173"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    client = None
    try:
        client = create_mongo_client()
        client.admin.command("ping")
        db = client[get_mongo_db_name()]
        init_db(db[REPORTS_COLLECTION])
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
    allow_origins=_get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(stock_router)
app.include_router(reports_router)
