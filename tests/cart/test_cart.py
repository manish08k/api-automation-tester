"""Cart: add/update/remove/clear, boundary quantities, invalid product ids."""
import allure
import jsonschema
import pytest

from api.schemas.order_schema import CART_OUT_SCHEMA
from database.queries import count_cart_items_for_user


@allure.feature("Cart")
@pytest.mark.regression
class TestCart:
    def test_get_empty_cart(self, authed_cart_client):
        response = authed_cart_client.get_cart()
        assert response.status_code == 200
        body = response.json()
        jsonschema.validate(instance=body, schema=CART_OUT_SCHEMA)
        assert body["items"] == []
        assert body["total"] == 0

    def test_add_item_to_cart(self, authed_cart_client, sample_product):
        response = authed_cart_client.add_item(sample_product["id"], quantity=2)
        assert response.status_code == 201
        body = response.json()
        assert body["quantity"] == 2
        assert body["unit_price"] == pytest.approx(sample_product["price"])
        assert body["line_total"] == pytest.approx(sample_product["price"] * 2)

    @pytest.mark.db
    def test_cart_item_count_matches_database(self, authed_cart_client, sample_product, registered_user):
        authed_cart_client.add_item(sample_product["id"], quantity=1)
        assert count_cart_items_for_user(registered_user["id"]) == 1

    def test_add_same_product_twice_merges_quantity(self, authed_cart_client, sample_product):
        authed_cart_client.add_item(sample_product["id"], quantity=2)
        response = authed_cart_client.add_item(sample_product["id"], quantity=3)
        assert response.status_code == 201
        assert response.json()["quantity"] == 5

    def test_add_item_invalid_product(self, authed_cart_client):
        response = authed_cart_client.add_item("00000000-0000-0000-0000-000000000000", quantity=1)
        assert response.status_code == 404

    def test_add_item_exceeding_inventory(self, authed_cart_client, sample_product):
        response = authed_cart_client.add_item(
            sample_product["id"], quantity=sample_product["inventory_count"] + 1
        )
        assert response.status_code == 400
        assert "inventory" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -1])
    def test_add_item_invalid_quantity(self, authed_cart_client, sample_product, quantity):
        response = authed_cart_client.request(
            "POST",
            "/cart/items",
            json_body={"product_id": sample_product["id"], "quantity": quantity},
        )
        assert response.status_code == 422

    def test_update_cart_item_quantity(self, authed_cart_client, cart_with_item):
        response = authed_cart_client.update_item(cart_with_item["id"], quantity=5)
        assert response.status_code == 200
        assert response.json()["quantity"] == 5

    def test_update_nonexistent_cart_item(self, authed_cart_client):
        response = authed_cart_client.update_item("00000000-0000-0000-0000-000000000000", quantity=1)
        assert response.status_code == 404

    def test_remove_cart_item(self, authed_cart_client, cart_with_item):
        response = authed_cart_client.remove_item(cart_with_item["id"])
        assert response.status_code == 204

        cart = authed_cart_client.get_cart().json()
        assert cart["items"] == []

    def test_clear_cart(self, authed_cart_client, cart_with_item):
        response = authed_cart_client.clear_cart()
        assert response.status_code == 204

        cart = authed_cart_client.get_cart().json()
        assert cart["items"] == []
        assert cart["total"] == 0

    def test_cart_is_scoped_to_user(self, config, authed_cart_client, cart_with_item):
        """A second user's cart must not see the first user's items."""
        from api.clients.auth_client import AuthClient
        from api.clients.cart_client import CartClient
        from test_data.generators import random_user

        other_auth = AuthClient(base_url=config.base_url)
        other = random_user()
        other_auth.register(other.email, other.password, other.full_name)
        other_token = other_auth.login_and_get_token(other.email, other.password)
        other_auth.close()

        other_cart_client = CartClient(base_url=config.base_url, token=other_token)
        response = other_cart_client.get_cart()
        assert response.status_code == 200
        assert response.json()["items"] == []
        other_cart_client.close()
