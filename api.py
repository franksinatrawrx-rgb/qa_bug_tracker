import sqlite3
from pwdlib import PasswordHash
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal
import jwt
import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
DB_FILE = Path(__file__).resolve().parent / "bugs.db"
app = FastAPI()
password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)
SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
class BugCreate(BaseModel):
    name: str
    priority: Literal["Low", "Medium", "High"]
class UserCreate(BaseModel):
    username: str
    password: str
def create_access_token(user_id: int):
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    return token    
@app.post("/register", status_code=201)
def register(user: UserCreate):
    hashed_password = password_hash.hash(user.password) 
    conn = sqlite3.connect(DB_FILE)

    try:
        cursor = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (user.username, hashed_password)
        )

        conn.commit()
        user_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    finally:
        conn.close()

    return {
        "id": user_id,
        "username": user.username
    }      
@app.post("/login")
def login(user: UserCreate):
    conn = sqlite3.connect(DB_FILE)

    try:
        result = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (user.username,)
        ).fetchone()
    finally:
        conn.close()

    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    user_id, stored_hash = result

    if not password_hash.verify(user.password, stored_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    access_token = create_access_token(user_id)

    return {
        "access_token": access_token,
        "token_type": "bearer"
        }

@app.post("/bugs", status_code=201)
def create_bug(bug: BugCreate):
    conn = sqlite3.connect(DB_FILE)

    cursor = conn.execute(
        "INSERT INTO bugs (name, priority, status) VALUES (?, ?, ?)",
        (bug.name, bug.priority, "Open")
    )

    conn.commit()

    new_id = cursor.lastrowid

    conn.close()

    return {
        "id": new_id,
        "name": bug.name,
        "priority": bug.priority,
        "status": "Open"
    }
@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/bugs/{bug_id}")
def get_bug(bug_id: int):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row

    row = conn.execute(
        "SELECT * FROM bugs WHERE id = ?",
        (bug_id,)
    ).fetchone()

    conn.close()

    if row is None:
        raise HTTPException(
        status_code=404,
        detail="Баг не найден"
    )
    return dict(row)
@app.get("/users/me")
def get_me(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Token required"
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]}
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    conn = sqlite3.connect(DB_FILE)

    try:
        user = conn.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

    finally:
        conn.close()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return {
        "id": user[0],
        "username": user[1]
    }
@app.get("/admin/check")
def admin_check(current_user: dict = Depends(get_me)):
    conn = sqlite3.connect(DB_FILE)

    try:
        row = conn.execute(
            "SELECT role FROM users WHERE id = ?",
            (current_user["id"],)
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    if row[0] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return {
        "message": "Admin access granted",
        "username": current_user["username"]
    }