"""User input validation: boundary and invalid-payload cases."""
import allure
import pytest


@allure.feature("Users")
@allure.story("Validation")
@pytest.mark.regression
class TestUsersValidation:
    def test_update_profile_password_too_short(self, authed_user_client):
        response = authed_user_client.update_me(password="short1")
        assert response.status_code == 422

    def test_update_profile_empty_full_name_rejected(self, authed_user_client):
        response = authed_user_client.update_me(full_name="")
        assert response.status_code == 422

    def test_update_profile_no_fields_is_noop(self, authed_user_client, registered_user):
        response = authed_user_client.update_me()
        assert response.status_code == 200
        assert response.json()["full_name"] == registered_user["full_name"]

    def test_update_profile_new_password_can_login(self, authed_user_client, auth_client, registered_user):
        new_password = "NewPassword123"
        update_response = authed_user_client.update_me(password=new_password)
        assert update_response.status_code == 200

        login_response = auth_client.login(registered_user["email"], new_password)
        assert login_response.status_code == 200

        old_login_response = auth_client.login(registered_user["email"], registered_user["password"])
        assert old_login_response.status_code == 401
