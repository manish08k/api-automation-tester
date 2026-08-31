"""Auth resource client: register, login."""
from api.clients.base_client import BaseAPIClient


class AuthClient(BaseAPIClient):
    def register(self, email: str, password: str, full_name: str):
        return self.post(
            "/auth/register",
            json_body={"email": email, "password": password, "full_name": full_name},
            auth_required=False,
        )

    def login(self, email: str, password: str):
        return self.post(
            "/auth/login",
            json_body={"email": email, "password": password},
            auth_required=False,
        )

    def login_and_get_token(self, email: str, password: str) -> str:
        response = self.login(email, password)
        response.raise_for_status()
        return response.json()["access_token"]
