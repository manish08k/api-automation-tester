"""Registration: positive, negative, boundary, and schema-validation tests."""
import allure
import jsonschema
import pytest

from api.schemas.user_schema import USER_OUT_SCHEMA
from test_data.generators import invalid_emails, random_user, weak_passwords


@allure.feature("Authentication")
@allure.story("Registration")
@pytest.mark.regression
class TestRegister:
    def test_register_success(self, auth_client):
        user = random_user()
        response = auth_client.register(user.email, user.password, user.full_name)

        assert response.status_code == 201
        assert response.headers["content-type"].startswith("application/json")

        body = response.json()
        jsonschema.validate(instance=body, schema=USER_OUT_SCHEMA)

        assert body["email"] == user.email
        assert body["full_name"] == user.full_name
        assert body["role"] == "customer"
        assert body["is_active"] is True
        assert "password" not in body
        assert "hashed_password" not in body
        assert response.elapsed.total_seconds() < 3

    def test_register_duplicate_email(self, auth_client):
        user = random_user()
        first = auth_client.register(user.email, user.password, user.full_name)
        assert first.status_code == 201

        second = auth_client.register(user.email, user.password, user.full_name)
        assert second.status_code == 409
        assert "already registered" in second.json()["detail"].lower()

    @pytest.mark.parametrize("bad_email", invalid_emails())
    def test_register_invalid_email(self, auth_client, bad_email):
        user = random_user()
        response = auth_client.register(bad_email, user.password, user.full_name)
        assert response.status_code == 422

    @pytest.mark.parametrize("weak_password", weak_passwords())
    def test_register_weak_password(self, auth_client, weak_password):
        user = random_user()
        response = auth_client.register(user.email, weak_password, user.full_name)
        assert response.status_code == 422

    def test_register_missing_full_name(self, auth_client):
        user = random_user()
        response = auth_client.request(
            "POST",
            "/auth/register",
            json_body={"email": user.email, "password": user.password},
            auth_required=False,
        )
        assert response.status_code == 422
        errors = response.json()["detail"]
        assert any("full_name" in str(e.get("loc", "")) for e in errors)

    def test_register_extra_unexpected_field_is_ignored(self, auth_client):
        """FastAPI/Pydantic ignores unknown fields by default; verify that
        contract without accidentally accepting attacker-controlled fields
        like `role`."""
        user = random_user()
        response = auth_client.request(
            "POST",
            "/auth/register",
            json_body={
                "email": user.email,
                "password": user.password,
                "full_name": user.full_name,
                "role": "admin",  # should be ignored, not honored
            },
            auth_required=False,
        )
        assert response.status_code == 201
        assert response.json()["role"] == "customer"
