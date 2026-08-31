"""Mock payment processing endpoint.

This simulates a payment gateway without calling any external service:
- Card numbers ending in an even digit succeed.
- Card numbers ending in an odd digit fail (simulated decline).
- Idempotency key reuse returns the original payment instead of creating a duplicate.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Order, OrderStatus, Payment, PaymentStatus, User
from app.schemas import PaymentCreate, PaymentOut

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(Payment).filter(Payment.idempotency_key == payload.idempotency_key).first()
    if existing:
        return existing

    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this order")

    # Check for an existing payment BEFORE checking order status: once a payment
    # exists the order is no longer 'pending', so this ordering is what lets us
    # return a precise 409 (duplicate) instead of a misleading 400 (bad state).
    already_paid = db.query(Payment).filter(Payment.order_id == order.id).first()
    if already_paid:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order already has a payment")

    if order.status != OrderStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Order is not payable in status '{order.status.value}'",
        )

    if not payload.card_number.isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid card number")

    last_digit = int(payload.card_number[-1])
    success = last_digit % 2 == 0

    payment = Payment(
        order_id=order.id,
        amount=order.total_amount,
        status=PaymentStatus.success if success else PaymentStatus.failed,
        idempotency_key=payload.idempotency_key,
        provider_reference=f"mock_ref_{payload.idempotency_key[:8]}",
    )
    db.add(payment)

    order.status = OrderStatus.paid if success else OrderStatus.failed
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(payment_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    if payment.order.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    return payment
