"""Product CRUD: positive, negative, boundary, and DB-consistency tests."""
import allure
import jsonschema
import pytest

from api.schemas.product_schema import PRODUCT_OUT_SCHEMA
from database.queries import get_product_by_id
from test_data.generators import (
    boundary_prices,
    boundary_quantities,
    invalid_product_payloads,
    random_product,
)


@allure.feature("Products")
@pytest.mark.regression
class TestProductsCrud:
    def test_create_product_success(self, admin_product_client):
        data = random_product()
        response = admin_product_client.create_product(
            name=data.name,
            price=data.price,
            inventory_count=data.inventory_count,
            description=data.description,
        )
        assert response.status_code == 201
        body = response.json()
        jsonschema.validate(instance=body, schema=PRODUCT_OUT_SCHEMA)
        assert body["name"] == data.name
        assert body["price"] == pytest.approx(data.price)
        assert body["is_active"] is True

        admin_product_client.delete_product(body["id"])

    @pytest.mark.db
    def test_created_product_exists_in_database(self, sample_product):
        db_product = get_product_by_id(sample_product["id"])
        assert db_product is not None
        assert db_product["name"] == sample_product["name"]
        assert float(db_product["price"]) == pytest.approx(sample_product["price"])
        assert db_product["inventory_count"] == sample_product["inventory_count"]

    def test_get_product_by_id(self, product_client, sample_product):
        response = product_client.get_product(sample_product["id"])
        assert response.status_code == 200
        assert response.json()["id"] == sample_product["id"]

    def test_get_nonexistent_product(self, product_client):
        response = product_client.get_product("00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404

    def test_update_product_price(self, admin_product_client, sample_product):
        response = admin_product_client.update_product(sample_product["id"], price=42.5)
        assert response.status_code == 200
        assert response.json()["price"] == pytest.approx(42.5)

    @pytest.mark.db
    def test_update_product_reflected_in_database(self, admin_product_client, sample_product):
        admin_product_client.update_product(sample_product["id"], inventory_count=999)
        db_product = get_product_by_id(sample_product["id"])
        assert db_product["inventory_count"] == 999

    def test_delete_product(self, admin_product_client):
        data = random_product()
        create_response = admin_product_client.create_product(
            name=data.name, price=data.price, inventory_count=data.inventory_count
        )
        product_id = create_response.json()["id"]

        delete_response = admin_product_client.delete_product(product_id)
        assert delete_response.status_code == 204

        get_response = admin_product_client.get_product(product_id)
        assert get_response.status_code == 404

    @pytest.mark.db
    def test_deleted_product_removed_from_database(self, admin_product_client):
        data = random_product()
        create_response = admin_product_client.create_product(
            name=data.name, price=data.price, inventory_count=data.inventory_count
        )
        product_id = create_response.json()["id"]

        admin_product_client.delete_product(product_id)
        assert get_product_by_id(product_id) is None

    def test_create_product_requires_admin(self, authed_product_client):
        data = random_product()
        response = authed_product_client.create_product(
            name=data.name, price=data.price, inventory_count=data.inventory_count
        )
        assert response.status_code == 403

    @pytest.mark.parametrize("price", boundary_prices())
    def test_create_product_boundary_prices(self, admin_product_client, price):
        response = admin_product_client.create_product(
            name="Boundary Price Product", price=price, inventory_count=10
        )
        if price > 0:
            assert response.status_code == 201
            admin_product_client.delete_product(response.json()["id"])
        else:
            assert response.status_code == 422

    @pytest.mark.parametrize("quantity", boundary_quantities())
    def test_create_product_boundary_inventory(self, admin_product_client, quantity):
        response = admin_product_client.create_product(
            name="Boundary Inventory Product", price=10.0, inventory_count=quantity
        )
        if quantity >= 0:
            assert response.status_code == 201
            admin_product_client.delete_product(response.json()["id"])
        else:
            assert response.status_code == 422

    @pytest.mark.parametrize("payload", invalid_product_payloads())
    def test_create_product_invalid_payloads(self, admin_product_client, payload):
        response = admin_product_client.request("POST", "/products", json_body=payload)
        assert response.status_code == 422

    def test_create_product_invalid_json_body(self, admin_product_client, config):
        import httpx

        raw_response = httpx.post(
            f"{config.base_url}/products",
            content="{not valid json",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {admin_product_client.token}",
            },
        )
        assert raw_response.status_code == 422
