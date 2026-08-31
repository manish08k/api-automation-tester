"""Product resource client: CRUD + search/filter/pagination."""
from typing import Optional

from api.clients.base_client import BaseAPIClient


class ProductClient(BaseAPIClient):
    def create_product(
        self,
        name: str,
        price: float,
        inventory_count: int,
        description: Optional[str] = None,
        category_id: Optional[str] = None,
    ):
        return self.post(
            "/products",
            json_body={
                "name": name,
                "price": price,
                "inventory_count": inventory_count,
                "description": description,
                "category_id": category_id,
            },
        )

    def get_product(self, product_id: str):
        return self.get(f"/products/{product_id}")

    def list_products(self, **params):
        return self.get("/products", params=params)

    def update_product(self, product_id: str, **fields):
        return self.patch(f"/products/{product_id}", json_body=fields)

    def delete_product(self, product_id: str):
        return self.delete(f"/products/{product_id}")
