"""Cart resource client."""
from api.clients.base_client import BaseAPIClient


class CartClient(BaseAPIClient):
    def get_cart(self):
        return self.get("/cart")

    def add_item(self, product_id: str, quantity: int):
        return self.post("/cart/items", json_body={"product_id": product_id, "quantity": quantity})

    def update_item(self, item_id: str, quantity: int):
        return self.patch(f"/cart/items/{item_id}", json_body={"quantity": quantity})

    def remove_item(self, item_id: str):
        return self.delete(f"/cart/items/{item_id}")

    def clear_cart(self):
        return self.delete("/cart")
