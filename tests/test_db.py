import requests
import logging
from uuid import uuid4

BASE_URL = "http://127.0.0.1:8000"

logger = logging.getLogger(__name__)


def test_user_exists(db_connection, registered_user):
    username, _ = registered_user

    user = db_connection.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    assert user is not None
    assert isinstance(user[0], int)
    assert user[1] == username
    assert user[2].startswith("$argon2id$")
    assert user[3] == "user"


def test_registration_in_db(db_connection):

    username = f"test_{uuid4().hex}"
    password = "1234567"

    try:
        response = requests.post(
            f"{BASE_URL}/register",
            json={
                "username": username,
                "password": password
            },
            timeout=5
        )

        logger.info("POST /register: %s", response.status_code)

        assert response.status_code == 201

        data = response.json()

        user = db_connection.execute(
            "SELECT id, username, password_hash, role FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        assert user is not None
        assert user[0] == data["id"]
        assert user[1] == username
        assert user[2] != password
        assert user[2].startswith("$argon2id$")
        assert user[3] == "user"

    finally:
        db_connection.execute(
            "DELETE FROM users WHERE username = ?",
            (username,)
        )
        db_connection.commit()