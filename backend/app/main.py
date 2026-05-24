"""FastAPI 앱 진입점."""

from fastapi import FastAPI

app = FastAPI(title="review_system")


@app.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "ok"}
