from fastapi import FastAPI

from app.api.routes import health, farms
from app.core.config import settings


app = FastAPI(title=settings.app_name)

app.include_router(health.router, tags=["system"])
app.include_router(farms.router, prefix="/farms", tags=["farms"])


@app.get("/")
def root() -> dict[str, str]:
    return {"service": settings.app_name, "status": "running"}
