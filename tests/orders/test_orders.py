"""Order lifecycle: create, get, cancel, authorization, and DB verification."""
import allure
import jsonschema
import pytest

from api.schemas.order_schema import ORDER_OUT_SCHEMA
from database.queries import get_order_by_id, get_order_items, get_product_by_id
from utils.helpers import retry


@allure.feature("Orders")
@pytest.mark.regression
class TestOrders:
    def test_create_order_from_cart(self, authed_order_client, cart_with_item, sample_product):
        response = authed_order_client.create_order()
        assert response.status_code == 201

        body = response.json()
        jsonschema.validate(instance=body, schema=ORDER_OUT_SCHEMA)
        assert body["status"] == "pending"
        assert body["total_amount"] == pytest.approx(sample_product["price"] * 2)
        assert len(body["items"]) == 1
        assert body["items"][0]["product_id"] == sample_product["id"]
        assert body["items"][0]["quantity"] == 2

    def test_create_order_with_empty_cart_fails(self, authed_order_client):
        response = authed_order_client.create_order()
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()

    @pytest.mark.db
    def test_order_and_order_items_exist_in_database(self, created_order, sample_product):
        """POST /orders -> verify order -> verify order_items -> verify inventory."""

        def fetch_order():
            row = get_order_by_id(created_order["id"])
            assert row is not None
            return row

        db_order = retry(fetch_order)
        assert db_order["user_id"] == created_order["user_id"]
        assert float(db_order["total_amount"]) == pytest.approx(created_order["total_amount"])

        db_items = get_order_items(created_order["id"])
        assert len(db_items) == 1
        assert db_items[0]["product_id"] == sample_product["id"]
        assert db_items[0]["quantity"] == 2

    @pytest.mark.db
    def test_order_creation_decrements_inventory(self, created_order, sample_product):
        """Verify product inventory in the database dropped by the ordered quantity."""
        db_product = get_product_by_id(sample_product["id"])
        assert db_product["inventory_count"] == sample_product["inventory_count"] - 2

    def test_cart_quantity_beyond_current_stock_is_rejected(
        self, authed_cart_client, admin_product_client
    ):
        """Guards the invariant orders rely on: the cart can never hold more of
        a product than is currently in stock, since order creation trusts
        cart quantities without re-checking beyond the cart-add-time check."""
        from test_data.generators import random_product

        data = random_product()
        low_stock_response = admin_product_client.create_product(
            name=data.name, price=data.price, inventory_count=1
        )
        product = low_stock_response.json()

        authed_cart_client.add_item(product["id"], quantity=1)
        # Adding more merges to quantity=2, exceeding the 1 unit in stock.
        add_more_response = authed_cart_client.add_item(product["id"], quantity=1)
        assert add_more_response.status_code == 400

        admin_product_client.delete_product(product["id"])

    def test_get_order_by_id(self, authed_order_client, created_order):
        response = authed_order_client.get_order(created_order["id"])
        assert response.status_code == 200
        assert response.json()["id"] == created_order["id"]

    def test_get_nonexistent_order(self, authed_order_client):
        response = authed_order_client.get_order("00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404

    def test_list_my_orders_includes_created_order(self, authed_order_client, created_order):
        response = authed_order_client.list_my_orders()
        assert response.status_code == 200
        ids = [o["id"] for o in response.json()]
        assert created_order["id"] in ids

    def test_cancel_pending_order(self, authed_order_client, created_order):
        response = authed_order_client.cancel_order(created_order["id"])
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"

    @pytest.mark.db
    def test_cancel_order_restocks_inventory(
        self, authed_order_client, created_order, sample_product
    ):
        authed_order_client.cancel_order(created_order["id"])
        db_product = get_product_by_id(sample_product["id"])
        assert db_product["inventory_count"] == sample_product["inventory_count"]

    def test_cancel_already_cancelled_order_fails(self, authed_order_client, created_order):
        authed_order_client.cancel_order(created_order["id"])
        response = authed_order_client.cancel_order(created_order["id"])
        assert response.status_code == 400

    def test_unauthorized_order_access_without_token(self, config, created_order):
        from api.clients.order_client import OrderClient

        client = OrderClient(base_url=config.base_url)
        response = client.request("GET", f"/orders/{created_order['id']}", auth_required=False)
        assert response.status_code == 401
        client.close()
