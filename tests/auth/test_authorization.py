"""Authorization: role-based access control (customer vs admin)."""
import allure
import pytest

from test_data.generators import random_product


@allure.feature("Authentication")
@allure.story("Authorization")
@pytest.mark.regression
@pytest.mark.auth
class TestAuthorization:
    def test_customer_cannot_create_product(self, authed_product_client):
        data = random_product()
        response = authed_product_client.create_product(
            name=data.name, price=data.price, inventory_count=data.inventory_count
        )
        assert response.status_code == 403
        assert "admin" in response.json()["detail"].lower()

    def test_customer_cannot_delete_product(self, authed_product_client, sample_product):
        response = authed_product_client.delete_product(sample_product["id"])
        assert response.status_code == 403

    def test_customer_cannot_access_admin_user_list(self, config, auth_token):
        from api.clients.base_client import BaseAPIClient

        client = BaseAPIClient(base_url=config.base_url, token=auth_token)
        response = client.get("/admin/users")
        assert response.status_code == 403
        client.close()

    def test_admin_can_access_admin_user_list(self, config, admin_token):
        from api.clients.base_client import BaseAPIClient

        client = BaseAPIClient(base_url=config.base_url, token=admin_token)
        response = client.get("/admin/users")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        client.close()

    def test_customer_cannot_view_another_users_order(
        self, authed_order_client, config, created_order
    ):
        """A second, unrelated customer must not be able to view order details
        that belong to the first customer."""
        from api.clients.auth_client import AuthClient
        from api.clients.order_client import OrderClient
        from test_data.generators import random_user

        other_auth = AuthClient(base_url=config.base_url)
        other = random_user()
        other_auth.register(other.email, other.password, other.full_name)
        other_token = other_auth.login_and_get_token(other.email, other.password)
        other_auth.close()

        other_order_client = OrderClient(base_url=config.base_url, token=other_token)
        response = other_order_client.get_order(created_order["id"])
        assert response.status_code == 403
        other_order_client.close()

    def test_admin_can_view_any_order(self, config, admin_token, created_order):
        from api.clients.order_client import OrderClient

        admin_orders_client = OrderClient(base_url=config.base_url, token=admin_token)
        response = admin_orders_client.get_order(created_order["id"])
        assert response.status_code == 200
        admin_orders_client.close()
