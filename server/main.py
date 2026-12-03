import sqlite3
from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from server.database import get_connection, create_tables
from server.security import create_token, get_current_user_id, hash_password, verify_password

# A drug shows an expiry alert when it expires within this many days.
EXPIRY_ALERT_DAYS = 30

app = FastAPI(title="PocketPharma")
create_tables()


# ---------- Data the app sends to the server ----------

class SignupData(BaseModel):
    name: str
    email: str
    password: str

class LoginData(BaseModel):
    email: str
    password: str

class AddMedicationData(BaseModel):
    nfc_code: str
    expiry_date: date          # FastAPI checks it looks like "2027-05-31"
    dose: str | None = None    # optional, e.g. "1 tablet"


# ---------- Small helper ----------

def add_history(conn, user_id: int, action: str, drug_id: int):
    conn.execute(
        "INSERT INTO history (user_id, action, drug_id) VALUES (?, ?, ?)",
        (user_id, action, drug_id),
    )


# ---------- Accounts ----------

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

@app.post("/login")
def login(data: LoginData):
    conn = get_connection()
    user = conn.execute(
        "SELECT id, name, password_hash FROM users WHERE email = ?", (data.email,)
    ).fetchone()
    conn.close()
    # Same message for "no such email" and "wrong password",
    # so nobody can find out which emails are registered.
    if user is None or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return {"access_token": create_token(user["id"]), "token_type": "bearer", "name": user["name"]}


# ---------- Scan a tag ----------

@app.get("/scan/{nfc_code}")
def scan(nfc_code: str, user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    drug = conn.execute("SELECT * FROM drugs WHERE nfc_code = ?", (nfc_code,)).fetchone()
    if drug is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Unknown tag")
    mine = conn.execute(
        "SELECT id FROM my_medications WHERE user_id = ? AND drug_id = ? AND active = 1",
        (user_id, drug["id"]),
    ).fetchone()
    conn.close()
    # my_medication_id tells the app what to offer:
    # None -> "Add to my list", a number -> "Remove from my list".
    return {"drug": dict(drug), "my_medication_id": mine["id"] if mine else None}


# ---------- My medications ----------

@app.get("/my-medications")
def list_my_medications(user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT m.id, m.dose, m.expiry_date, d.name, d.strength, d.instructions,
               (SELECT MAX(taken_at) FROM doses_taken WHERE my_medication_id = m.id) AS last_taken
        FROM my_medications m
        JOIN drugs d ON d.id = m.drug_id
        WHERE m.user_id = ? AND m.active = 1
        ORDER BY m.expiry_date
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.post("/my-medications", status_code=201)
def add_my_medication(data: AddMedicationData, user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    drug = conn.execute("SELECT id FROM drugs WHERE nfc_code = ?", (data.nfc_code,)).fetchone()
    if drug is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Unknown tag")
    already = conn.execute(
        "SELECT id FROM my_medications WHERE user_id = ? AND drug_id = ? AND active = 1",
        (user_id, drug["id"]),
    ).fetchone()
    if already:
        conn.close()
        raise HTTPException(status_code=400, detail="This drug is already in your list")
    cursor = conn.execute(
        "INSERT INTO my_medications (user_id, drug_id, dose, expiry_date) VALUES (?, ?, ?, ?)",
        (user_id, drug["id"], data.dose, data.expiry_date.isoformat()),
    )
    add_history(conn, user_id, "added", drug["id"])
    conn.commit()
    conn.close()
    return {"id": cursor.lastrowid}

def get_my_medication(conn, medication_id: int, user_id: int):
    # Find the medication only if it belongs to this user and is still active.
    # Another user's id gives 404, so nobody can touch someone else's list.
    row = conn.execute(
        "SELECT * FROM my_medications WHERE id = ? AND user_id = ? AND active = 1",
        (medication_id, user_id),
    ).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Medication not found")
    return row

@app.delete("/my-medications/{medication_id}")
def remove_my_medication(medication_id: int, user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    med = get_my_medication(conn, medication_id, user_id)
    # "Soft delete": we only mark it inactive, so its doses and history stay.
    conn.execute("UPDATE my_medications SET active = 0 WHERE id = ?", (medication_id,))
    add_history(conn, user_id, "removed", med["drug_id"])
    conn.commit()
    conn.close()
    return {"message": "Removed"}

@app.post("/my-medications/{medication_id}/take", status_code=201)
def take_dose(medication_id: int, user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    med = get_my_medication(conn, medication_id, user_id)
    conn.execute("INSERT INTO doses_taken (my_medication_id) VALUES (?)", (medication_id,))
    add_history(conn, user_id, "took", med["drug_id"])
    conn.commit()
    conn.close()
    return {"message": "Dose saved"}


# ---------- History ----------

@app.get("/history")
def get_history(user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT h.action, h.created_at, d.name AS drug_name
        FROM history h
        LEFT JOIN drugs d ON d.id = h.drug_id
        WHERE h.user_id = ?
        ORDER BY h.id DESC
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ---------- Expiry alerts ----------

@app.get("/alerts/expiry")
def expiry_alerts(user_id: int = Depends(get_current_user_id)):
    rows = list_my_medications(user_id)
    alerts = []
    for med in rows:
        days_left = (date.fromisoformat(med["expiry_date"]) - date.today()).days
        if days_left <= EXPIRY_ALERT_DAYS:
            alerts.append({
                "id": med["id"],
                "name": med["name"],
                "expiry_date": med["expiry_date"],
                "days_left": days_left,          # negative = already expired
                "expired": days_left < 0,
            })
    return alerts
