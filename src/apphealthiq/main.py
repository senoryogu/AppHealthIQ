import structlog
import uvicorn
from fastapi import FastAPI
from fastapi.routing import APIRouter

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

app = FastAPI(
    title="AppHealthIQ",
    version="0.1.0",
    description="Application Health Monitoring Service",
)

router = APIRouter(prefix="/api/v1")


@router.get("/health/live")
async def liveness() -> dict:
    return {"status": "alive"}


app.include_router(router)

if __name__ == "__main__":
    uvicorn.run("apphealthiq.main:app", host="0.0.0.0", port=8000, reload=True)
