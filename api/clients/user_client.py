"""User resource client: profile + admin user management."""
from api.clients.base_client import BaseAPIClient


class UserClient(BaseAPIClient):
    def get_me(self):
        return self.get("/users/me")

    def update_me(self, full_name: str = None, password: str = None):
        body = {}
        if full_name is not None:
            body["full_name"] = full_name
        if password is not None:
            body["password"] = password
        return self.patch("/users/me", json_body=body)

    def get_user(self, user_id: str):
        return self.get(f"/users/{user_id}")

    def delete_user(self, user_id: str):
        return self.delete(f"/users/{user_id}")
