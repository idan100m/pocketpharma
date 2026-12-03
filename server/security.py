import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

# Read the .env file (if it exists) into environment variables.
load_dotenv()

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env and set it.")

TOKEN_DAYS = int(os.environ.get("TOKEN_DAYS", "7"))
ALGORITHM = "HS256"

password_hasher = PasswordHash.recommended()

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)

def create_token(user_id: int) -> str:
    # "sub" (subject) = who the token belongs to. "exp" = when it stops working.
    expires = datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS)
    payload = {"sub": str(user_id), "exp": expires}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# HTTPBearer reads the header "Authorization: Bearer <token>" from each request.
bearer = HTTPBearer()

def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> int:
    # Any route that asks for this gets the logged-in user's id,
    # or the request is stopped with 401 if the token is bad or expired.
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return int(payload["sub"])
