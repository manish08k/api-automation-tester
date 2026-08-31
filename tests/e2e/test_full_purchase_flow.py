"""
Main demonstration test: a complete end-to-end purchase scenario that
exercises the whole system in one realistic user journey.

    Register -> Login -> Get Token -> Create Product (admin) ->
    Add Product to Cart -> Checkout -> Create Order -> Mock Payment ->
    Verify Order API -> Verify Order in Database -> Verify Inventory

Every step validates BOTH the API response (status, schema, business
values) and the underlying PostgreSQL state, so this single test proves
API, business logic, and database layers all agree with each other.
"""
import allure
import jsonschema
import pytest

from api.clients.auth_client import AuthClient
from api.clients.cart_client import CartClient
from api.clients.order_client import OrderClient
from api.clients.payment_client import PaymentClient
from api.clients.product_client import ProductClient
from api.schemas.order_schema import ORDER_OUT_SCHEMA, PAYMENT_OUT_SCHEMA
from database.queries import (
    get_order_by_id,
    get_order_items,
    get_payment_by_order_id,
    get_product_by_id,
    get_user_by_email,
    sum_order_items_total,
)
from test_data.generators import random_card_number, random_product, random_user
from utils.helpers import retry


@allure.feature("End-to-End")
@allure.story("Full purchase journey")
@pytest.mark.e2e
@pytest.mark.regression
def test_full_purchase_flow(config, admin_token):
    new_user = random_user(prefix="e2e")
    product_data = random_product()

    auth_client = AuthClient(base_url=config.base_url)
    admin_product_client = ProductClient(base_url=config.base_url, token=admin_token)

    try:
        # 1. Register
        with allure.step("Register a new user"):
            register_response = auth_client.register(
                new_user.email, new_user.password, new_user.full_name
            )
            assert register_response.status_code == 201
            user_id = register_response.json()["id"]

        # 2. Login / Get Token
        with allure.step("Login and obtain a JWT access token"):
            login_response = auth_client.login(new_user.email, new_user.password)
            assert login_response.status_code == 200
            token = login_response.json()["access_token"]
            assert token

        cart_client = CartClient(base_url=config.base_url, token=token)
        order_client = OrderClient(base_url=config.base_url, token=token)
        payment_client = PaymentClient(base_url=config.base_url, token=token)

        # 3. Create Product (as admin)
        with allure.step("Create a product to purchase"):
            product_response = admin_product_client.create_product(
                name=product_data.name,
                price=product_data.price,
                inventory_count=product_data.inventory_count,
                description=product_data.description,
            )
            assert product_response.status_code == 201
            product = product_response.json()
            initial_inventory = product["inventory_count"]

        # 4. Add Product to Cart
        with allure.step("Add the product to the cart"):
            quantity = 3
            cart_response = cart_client.add_item(product["id"], quantity=quantity)
            assert cart_response.status_code == 201
            assert cart_response.json()["quantity"] == quantity

        # 5. Checkout / Create Order
        with allure.step("Checkout: create an order from the cart"):
            order_response = order_client.create_order()
            assert order_response.status_code == 201
            order = order_response.json()
            jsonschema.validate(instance=order, schema=ORDER_OUT_SCHEMA)

            expected_total = round(product_data.price * quantity, 2)
            assert order["status"] == "pending"
            assert order["total_amount"] == pytest.approx(expected_total)
            assert len(order["items"]) == 1
            assert order["items"][0]["product_id"] == product["id"]
            assert order["items"][0]["quantity"] == quantity

        # 6. Mock Payment
        with allure.step("Pay for the order via the mock payment gateway"):
            payment_response = payment_client.pay(
                order_id=order["id"],
                card_number=random_card_number(succeeds=True),
                idempotency_key=f"e2e-{order['id']}",
            )
            assert payment_response.status_code == 201
            payment = payment_response.json()
            jsonschema.validate(instance=payment, schema=PAYMENT_OUT_SCHEMA)
            assert payment["status"] == "success"
            assert payment["amount"] == pytest.approx(expected_total)

        # 7. Verify Order API reflects payment
        with allure.step("Verify order status updated to 'paid' via the API"):
            confirm_response = order_client.get_order(order["id"])
            assert confirm_response.status_code == 200
            assert confirm_response.json()["status"] == "paid"

        # 8. Verify Order in Database
        with allure.step("Verify order + order_items exist correctly in PostgreSQL"):
            def fetch_db_order():
                row = get_order_by_id(order["id"])
                assert row is not None
                return row

            db_order = retry(fetch_db_order)
            assert db_order["user_id"] == user_id
            assert db_order["status"] == "paid"
            assert float(db_order["total_amount"]) == pytest.approx(expected_total)

            db_items = get_order_items(order["id"])
            assert len(db_items) == 1
            assert db_items[0]["product_id"] == product["id"]
            assert db_items[0]["quantity"] == quantity

            # API total must match an independent recomputation from order_items
            assert sum_order_items_total(order["id"]) == pytest.approx(expected_total)

            db_payment = get_payment_by_order_id(order["id"])
            assert db_payment is not None
            assert db_payment["status"] == "success"

        # 9. Verify Inventory
        with allure.step("Verify product inventory was decremented in PostgreSQL"):
            db_product = get_product_by_id(product["id"])
            assert db_product["inventory_count"] == initial_inventory - quantity

        # 10. Sanity: the registered user is really persisted too
        with allure.step("Verify the registered user is persisted in PostgreSQL"):
            db_user = get_user_by_email(new_user.email)
            assert db_user is not None
            assert db_user["id"] == user_id

    finally:
        try:
            admin_product_client.delete_product(product["id"])
        except NameError:
            pass  # product was never created if an earlier step failed
        auth_client.close()
        admin_product_client.close()
