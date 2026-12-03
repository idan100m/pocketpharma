import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from server.database import get_connection, create_tables
from server.security import hash_password

app = FastAPI()
create_tables()

class SignupData(BaseModel):
    name: str
    email: str
    password: str

@app.post("/signup", status_code=201)
def signup(data: SignupData):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (data.name, data.email, hash_password(data.password)),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    finally:
        conn.close()
    return {"message": "User created"}