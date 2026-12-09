from uuid import uuid4
import pytest
import requests
import sqlite3
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

@pytest.fixture(scope="session")
def registered_user():
    username = f"qa_test_{uuid4().hex}"
    password = "123456"
    response = requests.post(
        f"{BASE_URL}/register",
        json={
            "username": username,
            "password": password
        },
        timeout=5
    )
    assert response.status_code == 201
    return username, password

@pytest.fixture(scope="session")
def access_token(registered_user):
    username, password = registered_user
    print("Получаем JWT через POST /login")
    response = requests.post(
        f"{BASE_URL}/login",
        json={
              "username": username,
              "password": password
        },
        timeout=5
    )

    assert response.status_code == 200

    return response.json()["access_token"]
DB_FILE = Path(__file__).resolve().parent.parent / "bugs.db"


@pytest.fixture(scope="function")
def db_connection():
    assert DB_FILE.is_file(), "База данных не найдена"

    conn = sqlite3.connect(DB_FILE)

    try:
        yield conn
    finally:
        conn.close()

