"""Payment resource client (mock gateway)."""
from api.clients.base_client import BaseAPIClient


class PaymentClient(BaseAPIClient):
    def pay(self, order_id: str, card_number: str, idempotency_key: str):
        return self.post(
            "/payments",
            json_body={
                "order_id": order_id,
                "card_number": card_number,
                "idempotency_key": idempotency_key,
            },
        )

    def get_payment(self, payment_id: str):
        return self.get(f"/payments/{payment_id}")
