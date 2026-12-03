import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.config import settings
from app.db import Base, engine, get_redis
from app.modules import catalog, orders, payments, users

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as err:
        logger.warning("Не удалось создать таблицы при старте: %s", err)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(users.router)
app.include_router(catalog.router)
app.include_router(orders.router)
app.include_router(payments.router)


@app.get("/health")
def health():
    db_ok = True
    redis_ok = True

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    try:
        get_redis().ping()
    except Exception:
        redis_ok = False

    return {
        "status": "ok",
        "db": "ok" if db_ok else "unavailable",
        "redis": "ok" if redis_ok else "unavailable",
    }
