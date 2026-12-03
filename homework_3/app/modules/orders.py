from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.db import Base, get_db, get_redis
from app.modules.catalog import get_product_info, take_from_stock
from app.modules.users import get_current_user_id

router = APIRouter(prefix="/orders", tags=["orders"])


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    qty: Mapped[int] = mapped_column(Integer)
    order: Mapped[Order] = relationship(back_populates="items")


class CartItemBody(BaseModel):
    product_id: int
    qty: int = Field(gt=0)


def cart_key(user_id: int) -> str:
    return f"cart:{user_id}"


def get_pending_order(db: Session, order_id: int, user_id: int) -> dict:
    order = db.get(Order, order_id)
    if not order or order.user_id != user_id:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    if order.status != "pending":
        raise HTTPException(status_code=409, detail=f"Заказ уже в статусе {order.status}")
    return {"id": order.id, "total_amount": float(order.total_amount)}


def set_order_paid(db: Session, order_id: int):
    order = db.get(Order, order_id)
    if order:
        order.status = "paid"


@router.post("/cart", status_code=201)
def add_to_cart(
    body: CartItemBody,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    get_product_info(db, body.product_id)
    r = get_redis()
    r.hincrby(cart_key(user_id), str(body.product_id), body.qty)
    return {"cart": r.hgetall(cart_key(user_id))}


@router.get("/cart")
def get_cart(user_id: int = Depends(get_current_user_id)):
    return {"cart": get_redis().hgetall(cart_key(user_id))}


@router.post("", status_code=201)
def create_order(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    r = get_redis()
    raw_cart = r.hgetall(cart_key(user_id))
    if not raw_cart:
        raise HTTPException(status_code=400, detail="Корзина пуста")

    order = Order(user_id=user_id, status="pending", total_amount=0)
    db.add(order)
    db.flush()

    total = 0.0
    for pid_str, qty_str in raw_cart.items():
        pid, qty = int(pid_str), int(qty_str)
        product = get_product_info(db, pid)
        take_from_stock(db, pid, qty)
        total += product["price"] * qty
        db.add(OrderItem(order_id=order.id, product_id=pid, title=product["title"], price=product["price"], qty=qty))

    order.total_amount = total
    db.commit()
    db.refresh(order)
    r.delete(cart_key(user_id))
    return {"id": order.id, "status": order.status, "total_amount": float(order.total_amount)}


@router.get("/{order_id}")
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    order = db.get(Order, order_id)
    if not order or order.user_id != user_id:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return {
        "id": order.id,
        "status": order.status,
        "total_amount": float(order.total_amount),
        "items": [
            {"product_id": i.product_id, "title": i.title, "price": float(i.price), "qty": i.qty}
            for i in order.items
        ],
    }
