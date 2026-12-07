# PocketPharma

A medication tracker, built fully in Python.
Scan the NFC tag on a medicine bottle and the drug, with that bottle's expiry date, is added to your personal list. You only type your dose.
Then tap "I took it", see your history, and get alerts before a drug expires.

**Version 1** = accounts and login, scan to add/remove a drug, "I took it", history, expiry alerts.
(In V1 you "scan" by typing the tag code, for example `NFC-001`.)

| Login | My meds | Scan | Alerts | History |
|---|---|---|---|---|
| ![](docs/screenshots/login.png) | ![](docs/screenshots/my-meds.png) | ![](docs/screenshots/scan.png) | ![](docs/screenshots/alerts.png) | ![](docs/screenshots/history.png) |

## Built with

- **FastAPI** server with **plain SQL** (Python's built-in `sqlite3`, no ORM)
- Passwords hashed with **Argon2** (`pwdlib`), login with **JWT** tokens (`pyjwt`)
- **Flet** app (Python UI) that talks to the server with `httpx`
- Tests with **pytest**

## How to run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. Make your settings file and put a real secret in it
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # paste this as SECRET_KEY in .env

# 2. Create the tables and add 5 demo drugs and their bottles (NFC-001 ... NFC-005)
python -m server.seed

# 3. Start the server (keep this terminal open)
uvicorn server.main:app --reload

# 4. In a second terminal (with the venv active), start the app
python app/main.py
```

The server's interactive docs are at http://127.0.0.1:8000/docs.

**Starting over:** if the tables changed, delete the database file and seed again:
`rm pocketpharma.db && python -m server.seed`

## Run the tests

```bash
python -m pytest
```

## API

| Method | Path | Login needed | What it does |
|---|---|---|---|
| POST | `/signup` | no | Create an account |
| POST | `/login` | no | Check email + password, return a token |
| GET | `/scan/{nfc_code}` | yes | Find the bottle for a tag (drug + expiry date), and say if it is in my list |
| GET | `/my-medications` | yes | My active drugs, with last time taken |
| POST | `/my-medications` | yes | Add a scanned bottle to my list (I only send my dose) |
| DELETE | `/my-medications/{id}` | yes | Remove a drug from my list |
| POST | `/my-medications/{id}/take` | yes | "I took it" |
| GET | `/history` | yes | Everything I did, newest first |
| GET | `/alerts/expiry` | yes | My drugs that expire within 30 days, or already expired |
