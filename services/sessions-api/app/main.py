from fastapi import FastAPI

app = FastAPI(title="GariGhor sessions-api", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": "sessions-api"}