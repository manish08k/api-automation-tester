"""FastAPI application entrypoint."""
import time

from fastapi import FastAPI, Request

from app.config import get_settings
from app.database import Base, engine
from app.routers import admin, auth, cart, categories, orders, payments, products, users

settings = get_settings()

app = FastAPI(title=settings.app_name, version=settings.app_version)


@app.on_event("startup")
def on_startup():
    # For this demo project we create tables directly instead of running
    # Alembic migrations, to keep setup to a single command. See README.
    Base.metadata.create_all(bind=engine)


@app.middleware("http")
async def add_response_time_header(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    response.headers["X-Response-Time-ms"] = str(round((time.time() - start) * 1000, 2))
    return response


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "environment": settings.environment}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(admin.router)
