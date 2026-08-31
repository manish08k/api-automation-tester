"""
Central PyTest fixtures shared by the whole suite.

Design notes:
- Each test gets its own freshly-registered user (via `registered_user` /
  `auth_token`) so tests don't collide with each other's data.
- `admin_token` logs in as a seeded admin account (created by
  `fixtures/seed_admin.py` at suite start, see `admin_seed` fixture below).
- Clients are created per-test and closed automatically.
- Cleanup: resources created directly via API clients in a test are tracked
  and deleted in a finalizer so the database doesn't accumulate test data
  across runs.
"""
import pytest

from api.clients.auth_client import AuthClient
from api.clients.cart_client import CartClient
from api.clients.order_client import OrderClient
from api.clients.payment_client import PaymentClient
from api.clients.product_client import ProductClient
from api.clients.user_client import UserClient
from config.settings import get_config
from database.connection import db_session
from sqlalchemy import text
from test_data.generators import random_password, random_user
from utils.logger import get_logger

logger = get_logger(__name__)


def pytest_configure(config):
    config.addinivalue_line("markers", "smoke: critical-path smoke tests")
    config.addinivalue_line("markers", "regression: full regression suite")
    config.addinivalue_line("markers", "e2e: end-to-end scenario tests")
    config.addinivalue_line("markers", "db: tests that verify database state")
    config.addinivalue_line("markers", "auth: authentication/authorization tests")
    config.addinivalue_line("markers", "slow: tests that are slower than typical")


@pytest.fixture(scope="session")
def config():
    return get_config()


# ---------------------------------------------------------------------------
# Admin seeding: ensures one admin account exists for admin-only test cases.
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def admin_credentials(config):
    return config.default_admin_email, config.default_admin_password


@pytest.fixture(scope="session", autouse=True)
def seed_admin(config, admin_credentials):
    """Creates the default admin user once per test session if missing,
    and promotes it to the admin role directly via SQL (the public API
    intentionally offers no self-service way to become admin)."""
    email, password = admin_credentials
    auth_client = AuthClient(base_url=config.base_url)

    response = auth_client.register(email=email, password=password, full_name="Seed Admin")
    if response.status_code not in (201, 409):
        raise RuntimeError(f"Failed to seed admin user: {response.status_code} {response.text}")

    with db_session() as session:
        session.execute(
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        session.commit()

    auth_client.close()
    yield


# ---------------------------------------------------------------------------
# Per-test clients
# ---------------------------------------------------------------------------

@pytest.fixture
def auth_client(config):
    client = AuthClient(base_url=config.base_url)
    yield client
    client.close()


@pytest.fixture
def user_client(config):
    client = UserClient(base_url=config.base_url)
    yield client
    client.close()


@pytest.fixture
def product_client(config):
    client = ProductClient(base_url=config.base_url)
    yield client
    client.close()


@pytest.fixture
def cart_client(config):
    client = CartClient(base_url=config.base_url)
    yield client
    client.close()


@pytest.fixture
def order_client(config):
    client = OrderClient(base_url=config.base_url)
    yield client
    client.close()


@pytest.fixture
def payment_client(config):
    client = PaymentClient(base_url=config.base_url)
    yield client
    client.close()


# ---------------------------------------------------------------------------
# Registered users / tokens
# ---------------------------------------------------------------------------

@pytest.fixture
def registered_user(auth_client):
    """Registers a brand-new random user and returns its credentials + API response."""
    candidate = random_user()
    response = auth_client.register(
        email=candidate.email, password=candidate.password, full_name=candidate.full_name
    )
    assert response.status_code == 201, f"Setup failed: could not register user: {response.text}"
    return {
        "email": candidate.email,
        "password": candidate.password,
        "full_name": candidate.full_name,
        "id": response.json()["id"],
    }


@pytest.fixture
def auth_token(auth_client, registered_user):
    """Logs in as `registered_user` and returns a bearer token."""
    return auth_client.login_and_get_token(registered_user["email"], registered_user["password"])


@pytest.fixture
def authed_user_client(config, auth_token):
    client = UserClient(base_url=config.base_url, token=auth_token)
    yield client
    client.close()


@pytest.fixture
def authed_product_client(config, auth_token):
    client = ProductClient(base_url=config.base_url, token=auth_token)
    yield client
    client.close()


@pytest.fixture
def authed_cart_client(config, auth_token):
    client = CartClient(base_url=config.base_url, token=auth_token)
    yield client
    client.close()


@pytest.fixture
def authed_order_client(config, auth_token):
    client = OrderClient(base_url=config.base_url, token=auth_token)
    yield client
    client.close()


@pytest.fixture
def authed_payment_client(config, auth_token):
    client = PaymentClient(base_url=config.base_url, token=auth_token)
    yield client
    client.close()


@pytest.fixture
def admin_token(auth_client, admin_credentials):
    email, password = admin_credentials
    return auth_client.login_and_get_token(email, password)


@pytest.fixture
def admin_product_client(config, admin_token):
    """Admin-privileged product client -- product create/update/delete require admin."""
    client = ProductClient(base_url=config.base_url, token=admin_token)
    yield client
    client.close()


@pytest.fixture
def admin_user_client(config, admin_token):
    client = UserClient(base_url=config.base_url, token=admin_token)
    yield client
    client.close()


# ---------------------------------------------------------------------------
# Domain fixtures: a ready-made product, a cart with an item, an order, etc.
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_product(admin_product_client):
    """Creates a product as admin and cleans it up afterwards."""
    from test_data.generators import random_product

    data = random_product()
    response = admin_product_client.create_product(
        name=data.name,
        price=data.price,
        inventory_count=data.inventory_count,
        description=data.description,
    )
    assert response.status_code == 201, f"Setup failed: could not create product: {response.text}"
    product = response.json()

    yield product

    admin_product_client.delete_product(product["id"])


@pytest.fixture
def cart_with_item(authed_cart_client, sample_product):
    """Adds `sample_product` to the current user's cart with quantity 2."""
    response = authed_cart_client.add_item(product_id=sample_product["id"], quantity=2)
    assert response.status_code == 201, f"Setup failed: could not add item to cart: {response.text}"
    return response.json()


@pytest.fixture
def created_order(authed_order_client, cart_with_item):
    """Creates an order from the current cart contents."""
    response = authed_order_client.create_order()
    assert response.status_code == 201, f"Setup failed: could not create order: {response.text}"
    return response.json()
