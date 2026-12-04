import requests
import pytest

BASE_URL = "http://127.0.0.1:8000"


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.auth
def test_login_success():
    response = requests.post(
        f"{BASE_URL}/login",
        json={
            "username": "qa_test2",
            "password": "123456"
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
    assert user_response.json()["username"] == "qa_test2"


@pytest.mark.regression
@pytest.mark.auth
@pytest.mark.negative
@pytest.mark.parametrize("username, password, expected_status", [
    ("qa_test2", "wrong_password", 401),
    ("unknown_user_999", "123456", 401),
    ("qa_test2", "", 401),
    ("", "123456", 401),
    ("", "", 401)
])
def test_login_invalid_credentials(username, password, expected_status):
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
def test_get_current_user(access_token):
    response = requests.get(
        f"{BASE_URL}/users/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        timeout=5
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == "qa_test2"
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