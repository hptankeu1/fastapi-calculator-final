from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import models  # noqa: F401  (registers models on Base.metadata)
from app.database import Base, engine
from app.routers import calculations, pages, users
from app.routers.pages import STATIC_DIR


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="FastAPI Calculator",
    version="1.1.0",
    description=(
        "JWT authentication and calculation BREAD.\n\n"
        "Front-end: [/register](/register) · [/login](/login) · [/dashboard](/dashboard)\n\n"
        "API: `POST /register` or `POST /login` returns an `access_token`. Click **Authorize**, "
        "paste it, then use the `/calculations` endpoints."
    ),
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(pages.router)
app.include_router(users.auth_router)
app.include_router(users.router)
app.include_router(calculations.router)


@app.get("/health", tags=["health"])
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
