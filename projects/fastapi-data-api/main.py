from fastapi import FastAPI

app = FastAPI(title="FastAPI Data API", version="0.1.0")


@app.get("/api/hello")
def hello():
    return {"status": "running", "message": "FastAPI Data API is live!"}
