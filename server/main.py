from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "PocketPharma server is running"}