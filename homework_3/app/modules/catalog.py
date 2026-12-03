import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, get_db, get_redis

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/catalog", tags=["catalog"])

PRODUCTS_CACHE_KEY = "catalog:products"


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    stock: Mapped[int] = mapped_column(Integer, default=0)


class ProductBody(BaseModel):
    title: str
    price: float = Field(gt=0)
    stock: int = Field(ge=0)


def drop_catalog_cache():
    try:
        get_redis().delete(PRODUCTS_CACHE_KEY)
    except Exception as err:
        logger.warning("Не удалось сбросить кэш каталога: %s", err)


def get_product_info(db: Session, product_id: int) -> dict:
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail=f"Товар {product_id} не найден")
    return {"id": product.id, "title": product.title, "price": float(product.price), "stock": product.stock}


def take_from_stock(db: Session, product_id: int, qty: int):
    product = db.get(Product, product_id)
    if not product or product.stock < qty:
        raise HTTPException(status_code=409, detail=f"Недостаточно товара {product_id} на складе")
    product.stock -= qty
    drop_catalog_cache()


@router.post("/products", status_code=201)
def create_product(body: ProductBody, db: Session = Depends(get_db)):
    product = Product(title=body.title, price=body.price, stock=body.stock)
    db.add(product)
    db.commit()
    db.refresh(product)
    drop_catalog_cache()
    return {"id": product.id, "title": product.title, "price": float(product.price), "stock": product.stock}


@router.get("/products")
def list_products(db: Session = Depends(get_db)):
    # если Redis недоступен (например при одиночном запуске контейнера), просто читаем из БД
    try:
        cached = get_redis().get(PRODUCTS_CACHE_KEY)
        if cached:
            return json.loads(cached)
    except Exception as err:
        logger.warning("Redis недоступен при чтении каталога: %s", err)

    items = [
        {"id": p.id, "title": p.title, "price": float(p.price), "stock": p.stock}
        for p in db.query(Product).order_by(Product.id).all()
    ]
    try:
        get_redis().setex(PRODUCTS_CACHE_KEY, 60, json.dumps(items))
    except Exception:
        pass
    return items
