from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, get_db
from app.modules.orders import get_pending_order, set_order_paid
from app.modules.users import get_current_user_id

router = APIRouter(prefix="/payments", tags=["payments"])


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(String(32), default="succeeded")


class PayBody(BaseModel):
    order_id: int


@router.post("", status_code=201)
def pay_order(
    body: PayBody,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    order = get_pending_order(db, body.order_id, user_id)
    payment = Payment(order_id=order["id"], user_id=user_id, amount=order["total_amount"], status="succeeded")
    db.add(payment)
    set_order_paid(db, order["id"])
    db.commit()
    db.refresh(payment)
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "amount": float(payment.amount),
        "status": payment.status,
    }


@router.get("/{payment_id}")
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    payment = db.get(Payment, payment_id)
    if not payment or payment.user_id != user_id:
        raise HTTPException(status_code=404, detail="Платёж не найден")
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "amount": float(payment.amount),
        "status": payment.status,
    }
