"""Product search, filtering, sorting, and pagination tests."""
import allure
import jsonschema
import pytest

from api.schemas.product_schema import PRODUCT_LIST_SCHEMA


@allure.feature("Products")
@allure.story("Search and filtering")
@pytest.mark.regression
class TestProductsSearch:
    @pytest.fixture
    def three_products(self, admin_product_client):
        created = []
        specs = [
            {"name": "Alpha Widget", "price": 10.0, "inventory_count": 5},
            {"name": "Beta Widget", "price": 20.0, "inventory_count": 15},
            {"name": "Gamma Gadget", "price": 30.0, "inventory_count": 25},
        ]
        for spec in specs:
            response = admin_product_client.create_product(**spec)
            created.append(response.json())

        yield created

        for product in created:
            admin_product_client.delete_product(product["id"])

    def test_list_products_schema(self, product_client):
        response = product_client.list_products(page=1, page_size=5)
        assert response.status_code == 200
        jsonschema.validate(instance=response.json(), schema=PRODUCT_LIST_SCHEMA)

    def test_search_by_name(self, product_client, three_products):
        response = product_client.list_products(q="Widget")
        assert response.status_code == 200
        names = [p["name"] for p in response.json()["items"]]
        assert any("Widget" in n for n in names)
        assert not any("Gadget" in n for n in names if n in [p["name"] for p in three_products])

    def test_filter_by_price_range(self, product_client, three_products):
        response = product_client.list_products(min_price=15, max_price=25)
        assert response.status_code == 200
        for item in response.json()["items"]:
            assert 15 <= item["price"] <= 25

    def test_pagination_page_size_respected(self, product_client, three_products):
        response = product_client.list_products(page=1, page_size=1)
        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) == 1
        assert body["page_size"] == 1

    def test_pagination_different_pages_return_different_items(self, product_client, three_products):
        page1 = product_client.list_products(page=1, page_size=1, sort_by="name", order="asc").json()
        page2 = product_client.list_products(page=2, page_size=1, sort_by="name", order="asc").json()
        assert page1["items"][0]["id"] != page2["items"][0]["id"]

    def test_sort_by_price_ascending(self, product_client, three_products):
        response = product_client.list_products(sort_by="price", order="asc", page_size=50)
        prices = [item["price"] for item in response.json()["items"]]
        assert prices == sorted(prices)

    def test_sort_by_price_descending(self, product_client, three_products):
        response = product_client.list_products(sort_by="price", order="desc", page_size=50)
        prices = [item["price"] for item in response.json()["items"]]
        assert prices == sorted(prices, reverse=True)

    def test_search_no_results(self, product_client):
        response = product_client.list_products(q="zzz_definitely_not_a_product_zzz")
        assert response.status_code == 200
        assert response.json()["items"] == []
        assert response.json()["total"] == 0

    def test_invalid_page_number_rejected(self, product_client):
        response = product_client.list_products(page=0)
        assert response.status_code == 422

    def test_page_size_over_limit_rejected(self, product_client):
        response = product_client.list_products(page_size=1000)
        assert response.status_code == 422

    def test_inactive_products_excluded_from_listing(self, admin_product_client, product_client):
        response = admin_product_client.create_product(
            name="Soon Inactive Product", price=15.0, inventory_count=5
        )
        product_id = response.json()["id"]
        admin_product_client.update_product(product_id, is_active=False)

        listing = product_client.list_products(q="Soon Inactive Product").json()
        ids = [p["id"] for p in listing["items"]]
        assert product_id not in ids

        admin_product_client.delete_product(product_id)
