import requests
import pytest

BASE_URL = "http://127.0.0.1:8000"


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.auth
def test_login_success(registered_user):
    username, password = registered_user

    response = requests.post(
        f"{BASE_URL}/login",
        json={
            "username": username,
            "password": password
        },
        timeout=5
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert "token_type" in data

    token = data["access_token"]

    assert isinstance(token, str)
    assert token.strip() != ""
    assert len(token.split(".")) == 3
    assert data["token_type"] == "bearer"

    user_response = requests.get(
        f"{BASE_URL}/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=5
    )

    assert user_response.status_code == 200
    assert user_response.json()["username"] == username


@pytest.mark.regression
@pytest.mark.auth
@pytest.mark.negative
@pytest.mark.parametrize("username_type, password, expected_status", [
    ("registered", "wrong_password", 401),
    ("unknown", None, 401),
    ("registered", "", 401),
    ("empty", None, 401),
    ("empty", "", 401)
])
def test_login_invalid_credentials(
    registered_user, username_type, password, expected_status
):
    registered_username, registered_password = registered_user

    usernames = {
        "registered": registered_username,
        "unknown": f"unknown_{registered_username}",
        "empty": ""
    }

    username = usernames[username_type]

    if password is None:
        password = registered_password

    response = requests.post(
        f"{BASE_URL}/login",
        json={
            "username": username,
            "password": password
        },
        timeout=5
    )

    assert response.status_code == expected_status

    data = response.json()

    assert data["detail"] == "Invalid username or password"
    assert "access_token" not in data


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.auth
def test_get_current_user(access_token, registered_user):
    username, _ = registered_user

    response = requests.get(
        f"{BASE_URL}/users/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        timeout=5
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == username
    assert isinstance(data["id"], int)


@pytest.mark.regression
@pytest.mark.negative
def test_user_admin_access(access_token):
    response = requests.get(
        f"{BASE_URL}/admin/check",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        timeout=5
    )

    assert response.status_code == 403