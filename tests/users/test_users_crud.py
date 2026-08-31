"""User CRUD tests, including API <-> database consistency checks."""
import allure
import jsonschema
import pytest

from api.schemas.user_schema import USER_OUT_SCHEMA
from database.queries import get_user_by_id
from utils.helpers import retry


@allure.feature("Users")
@pytest.mark.regression
class TestUsersCrud:
    def test_get_my_profile(self, authed_user_client, registered_user):
        response = authed_user_client.get_me()
        assert response.status_code == 200

        body = response.json()
        jsonschema.validate(instance=body, schema=USER_OUT_SCHEMA)
        assert body["email"] == registered_user["email"]
        assert body["full_name"] == registered_user["full_name"]

    @pytest.mark.db
    def test_created_user_exists_in_database(self, registered_user):
        """POST /auth/register -> verify user exists in PostgreSQL."""

        def fetch():
            row = get_user_by_id(registered_user["id"])
            assert row is not None, "user not yet visible in database"
            return row

        db_user = retry(fetch)
        assert db_user["email"] == registered_user["email"]
        assert db_user["role"] == "customer"
        assert db_user["is_active"] is True

    def test_update_my_profile_full_name(self, authed_user_client):
        response = authed_user_client.update_me(full_name="Updated Name")
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated Name"

    @pytest.mark.db
    def test_update_my_profile_reflected_in_database(self, authed_user_client, registered_user):
        authed_user_client.update_me(full_name="DB Verified Name")
        db_user = get_user_by_id(registered_user["id"])
        assert db_user["full_name"] == "DB Verified Name"

    def test_get_user_requires_admin(self, authed_user_client, registered_user):
        response = authed_user_client.get_user(registered_user["id"])
        assert response.status_code == 403

    def test_admin_get_user_by_id(self, admin_user_client, registered_user):
        response = admin_user_client.get_user(registered_user["id"])
        assert response.status_code == 200
        assert response.json()["id"] == registered_user["id"]

    def test_admin_get_nonexistent_user(self, admin_user_client):
        response = admin_user_client.get_user("00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404

    @pytest.mark.db
    def test_admin_delete_user_removes_from_database(self, admin_user_client, registered_user):
        response = admin_user_client.delete_user(registered_user["id"])
        assert response.status_code == 204

        assert get_user_by_id(registered_user["id"]) is None

    def test_get_my_profile_unauthorized_without_token(self, user_client):
        response = user_client.request("GET", "/users/me", auth_required=False)
        assert response.status_code == 401
