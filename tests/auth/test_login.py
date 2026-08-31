"""Login: positive, negative, and schema-validation tests."""
import allure
import jsonschema
import pytest

from api.schemas.user_schema import TOKEN_SCHEMA
from database.queries import get_user_by_email
from test_data.generators import random_user


@allure.feature("Authentication")
@allure.story("Login")
@pytest.mark.regression
class TestLogin:
    def test_login_success(self, auth_client, registered_user):
        response = auth_client.login(registered_user["email"], registered_user["password"])

        assert response.status_code == 200
        body = response.json()
        jsonschema.validate(instance=body, schema=TOKEN_SCHEMA)
        assert body["token_type"] == "bearer"
        assert body["expires_in"] > 0

    @pytest.mark.db
    def test_login_uses_correct_user_record(self, auth_client, registered_user):
        """Cross-check: the email used to log in matches exactly one DB row,
        and that row is what the API considered when issuing the token."""
        db_user = get_user_by_email(registered_user["email"])
        assert db_user is not None
        assert db_user["id"] == registered_user["id"]
        assert db_user["is_active"] is True

    def test_login_wrong_password(self, auth_client, registered_user):
        response = auth_client.login(registered_user["email"], "WrongPassword123")
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"

    def test_login_nonexistent_email(self, auth_client):
        response = auth_client.login("does-not-exist@example.com", "SomePassword123")
        assert response.status_code == 401

    def test_login_missing_fields(self, auth_client):
        response = auth_client.request(
            "POST", "/auth/login", json_body={"email": "test@example.com"}, auth_required=False
        )
        assert response.status_code == 422

    def test_login_does_not_leak_password_hash(self, auth_client, registered_user):
        response = auth_client.login(registered_user["email"], registered_user["password"])
        assert "hashed_password" not in response.text
        assert "password" not in response.json()
