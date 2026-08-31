"""
Raw SQL verification queries used by tests to independently confirm what the
API reports. Kept as plain SQL (rather than importing the app's ORM models)
so DB-verification tests exercise the actual schema/contract, not the app's
in-process object graph.
"""
from typing import Optional

from sqlalchemy import text

from database.connection import db_session


def get_user_by_email(email: str) -> Optional[dict]:
    with db_session() as session:
        row = session.execute(
            text("SELECT id, email, full_name, role, is_active FROM users WHERE email = :email"),
            {"email": email},
        ).mappings().first()
        return dict(row) if row else None


def get_user_by_id(user_id: str) -> Optional[dict]:
    with db_session() as session:
        row = session.execute(
            text("SELECT id, email, full_name, role, is_active FROM users WHERE id = :id"),
            {"id": user_id},
        ).mappings().first()
        return dict(row) if row else None


def get_product_by_id(product_id: str) -> Optional[dict]:
    with db_session() as session:
        row = session.execute(
            text(
                "SELECT id, name, price, inventory_count, is_active "
                "FROM products WHERE id = :id"
            ),
            {"id": product_id},
        ).mappings().first()
        return dict(row) if row else None


def get_order_by_id(order_id: str) -> Optional[dict]:
    with db_session() as session:
        row = session.execute(
            text(
                "SELECT id, user_id, status, total_amount FROM orders WHERE id = :id"
            ),
            {"id": order_id},
        ).mappings().first()
        return dict(row) if row else None


def get_order_items(order_id: str) -> list[dict]:
    with db_session() as session:
        rows = session.execute(
            text(
                "SELECT id, order_id, product_id, quantity, unit_price "
                "FROM order_items WHERE order_id = :order_id"
            ),
            {"order_id": order_id},
        ).mappings().all()
        return [dict(r) for r in rows]


def get_payment_by_order_id(order_id: str) -> Optional[dict]:
    with db_session() as session:
        row = session.execute(
            text(
                "SELECT id, order_id, amount, status, idempotency_key "
                "FROM payments WHERE order_id = :order_id"
            ),
            {"order_id": order_id},
        ).mappings().first()
        return dict(row) if row else None


def count_cart_items_for_user(user_id: str) -> int:
    with db_session() as session:
        return session.execute(
            text("SELECT COUNT(*) FROM cart_items WHERE user_id = :user_id"),
            {"user_id": user_id},
        ).scalar_one()


def sum_order_items_total(order_id: str) -> float:
    """Independently recompute an order's total from order_items, for
    API-vs-DB consistency checks."""
    with db_session() as session:
        result = session.execute(
            text(
                "SELECT COALESCE(SUM(quantity * unit_price), 0) "
                "FROM order_items WHERE order_id = :order_id"
            ),
            {"order_id": order_id},
        ).scalar_one()
        return float(result)


def execute_raw(sql: str, params: Optional[dict] = None):
    """Escape hatch for ad-hoc verification queries in tests."""
    with db_session() as session:
        result = session.execute(text(sql), params or {})
        if result.returns_rows:
            return [dict(r) for r in result.mappings().all()]
        return None
