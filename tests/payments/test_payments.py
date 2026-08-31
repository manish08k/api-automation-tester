"""
Payment tests against the mocked payment gateway.

Mock rule (see app/routers/payments.py): card numbers ending in an even
digit succeed, odd digit fail. This lets us deterministically test both
outcomes without a real payment provider.
"""
import allure
import jsonschema
import pytest

from api.schemas.order_schema import PAYMENT_OUT_SCHEMA
from database.queries import get_payment_by_order_id
from test_data.generators import random_card_number
from utils.helpers import unique_string


@allure.feature("Payments")
@pytest.mark.regression
class TestPayments:
    def test_successful_payment(self, authed_payment_client, created_order):
        response = authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-success"),
        )
        assert response.status_code == 201
        body = response.json()
        jsonschema.validate(instance=body, schema=PAYMENT_OUT_SCHEMA)
        assert body["status"] == "success"
        assert body["amount"] == pytest.approx(created_order["total_amount"])

    @pytest.mark.db
    def test_successful_payment_updates_order_status_in_database(
        self, authed_payment_client, authed_order_client, created_order
    ):
        authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-success-db"),
        )
        order_response = authed_order_client.get_order(created_order["id"])
        assert order_response.json()["status"] == "paid"

        db_payment = get_payment_by_order_id(created_order["id"])
        assert db_payment is not None
        assert db_payment["status"] == "success"

    def test_failed_payment(self, authed_payment_client, created_order):
        response = authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=False),
            idempotency_key=unique_string("pay-fail"),
        )
        assert response.status_code == 201
        assert response.json()["status"] == "failed"

    @pytest.mark.db
    def test_failed_payment_updates_order_status_in_database(
        self, authed_payment_client, authed_order_client, created_order
    ):
        authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=False),
            idempotency_key=unique_string("pay-fail-db"),
        )
        order_response = authed_order_client.get_order(created_order["id"])
        assert order_response.json()["status"] == "failed"

    def test_invalid_card_number_rejected(self, authed_payment_client, created_order):
        response = authed_payment_client.pay(
            order_id=created_order["id"],
            card_number="not-a-card-number",
            idempotency_key=unique_string("pay-invalid"),
        )
        assert response.status_code == 400

    def test_payment_for_nonexistent_order(self, authed_payment_client):
        response = authed_payment_client.pay(
            order_id="00000000-0000-0000-0000-000000000000",
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-noorder"),
        )
        assert response.status_code == 404

    def test_duplicate_payment_for_same_order_rejected(
        self, authed_payment_client, created_order
    ):
        first = authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-dup-first"),
        )
        assert first.status_code == 201

        second = authed_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-dup-second"),
        )
        assert second.status_code == 409

    def test_idempotent_replay_returns_same_payment(self, authed_payment_client, created_order):
        """Sending the same idempotency key twice must return the original
        payment, not create (or attempt to create) a second one."""
        key = unique_string("pay-idempotent")
        first = authed_payment_client.pay(
            order_id=created_order["id"], card_number=random_card_number(succeeds=True), idempotency_key=key
        )
        second = authed_payment_client.pay(
            order_id=created_order["id"], card_number=random_card_number(succeeds=True), idempotency_key=key
        )
        assert first.status_code == 201
        assert second.status_code == 201
        assert first.json()["id"] == second.json()["id"]

    def test_payment_for_another_users_order_forbidden(self, config, authed_payment_client, created_order):
        from api.clients.auth_client import AuthClient
        from api.clients.payment_client import PaymentClient
        from test_data.generators import random_user

        other_auth = AuthClient(base_url=config.base_url)
        other = random_user()
        other_auth.register(other.email, other.password, other.full_name)
        other_token = other_auth.login_and_get_token(other.email, other.password)
        other_auth.close()

        other_payment_client = PaymentClient(base_url=config.base_url, token=other_token)
        response = other_payment_client.pay(
            order_id=created_order["id"],
            card_number=random_card_number(succeeds=True),
            idempotency_key=unique_string("pay-crossuser"),
        )
        assert response.status_code == 403
        other_payment_client.close()
