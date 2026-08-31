"""Order resource client."""
from api.clients.base_client import BaseAPIClient


class OrderClient(BaseAPIClient):
    def create_order(self):
        return self.post("/orders", json_body={})

    def get_order(self, order_id: str):
        return self.get(f"/orders/{order_id}")

    def list_my_orders(self):
        return self.get("/orders")

    def update_status(self, order_id: str, status: str):
        return self.patch(f"/orders/{order_id}/status", json_body={"status": status})

    def cancel_order(self, order_id: str):
        return self.update_status(order_id, "cancelled")
