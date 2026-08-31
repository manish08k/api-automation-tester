"""
Smoke tests: the smallest set of checks that prove the system is alive and
the critical path works. Meant to run first, and fast, in CI.
"""
import httpx
import pytest

from test_data.generators import random_product, random_user


@pytest.mark.smoke
def test_health_check(config):
    response = httpx.get(f"{config.base_url}/health", timeout=config.request_timeout)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


@pytest.mark.smoke
def test_register_login_smoke(auth_client):
    user = random_user()
    register_response = auth_client.register(user.email, user.password, user.full_name)
    assert register_response.status_code == 201

    login_response = auth_client.login(user.email, user.password)
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


@pytest.mark.smoke
def test_create_and_fetch_product_smoke(admin_product_client):
    data = random_product()
    create_response = admin_product_client.create_product(
        name=data.name, price=data.price, inventory_count=data.inventory_count
    )
    assert create_response.status_code == 201
    product_id = create_response.json()["id"]

    get_response = admin_product_client.get_product(product_id)
    assert get_response.status_code == 200
    assert get_response.json()["name"] == data.name

    admin_product_client.delete_product(product_id)


@pytest.mark.smoke
@pytest.mark.e2e
def test_purchase_flow_smoke(authed_order_client, authed_payment_client, created_order):
    """A minimal end-to-end smoke check: pay for an already-created order."""
    response = authed_payment_client.pay(
        order_id=created_order["id"],
        card_number="4111111111111112",  # ends in 2 -> succeeds
        idempotency_key=f"smoke-{created_order['id']}",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "success"
