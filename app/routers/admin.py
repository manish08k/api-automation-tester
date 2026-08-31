"""Admin-only operations."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import Order, User
from app.schemas import OrderOut, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_all_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).all()


@router.get("/orders", response_model=list[OrderOut])
def list_all_orders(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(Order).all()
