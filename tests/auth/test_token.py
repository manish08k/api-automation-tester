"""Token validity: expired/invalid/malformed tokens, unauthorized access."""
import allure
import pytest
from jose import jwt

from app.config import get_settings


@allure.feature("Authentication")
@allure.story("Token validation")
@pytest.mark.regression
@pytest.mark.auth
class TestToken:
    def test_access_protected_route_without_token(self, user_client):
        response = user_client.request("GET", "/users/me", auth_required=False)
        assert response.status_code == 401

    def test_access_protected_route_with_malformed_token(self, config):
        from api.clients.user_client import UserClient

        client = UserClient(base_url=config.base_url, token="not-a-real-jwt")
        response = client.get_me()
        assert response.status_code == 401
        client.close()

    def test_access_protected_route_with_expired_token(self, config, registered_user):
        settings = get_settings()
        expired_payload = {
            "sub": registered_user["id"],
            "role": "customer",
            "exp": 1,  # epoch far in the past
        }
        expired_token = jwt.encode(
            expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
        )

        from api.clients.user_client import UserClient

        client = UserClient(base_url=config.base_url, token=expired_token)
        response = client.get_me()
        assert response.status_code == 401
        client.close()

    def test_token_signed_with_wrong_secret_is_rejected(self, config, registered_user):
        settings = get_settings()
        bad_token = jwt.encode(
            {"sub": registered_user["id"], "role": "customer"},
            "wrong-secret-key",
            algorithm=settings.jwt_algorithm,
        )

        from api.clients.user_client import UserClient

        client = UserClient(base_url=config.base_url, token=bad_token)
        response = client.get_me()
        assert response.status_code == 401
        client.close()

    def test_valid_token_grants_access(self, authed_user_client, registered_user):
        response = authed_user_client.get_me()
        assert response.status_code == 200
        assert response.json()["id"] == registered_user["id"]
