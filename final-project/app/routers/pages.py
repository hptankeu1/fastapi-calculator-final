"""HTML pages for the front-end (served from app/static)."""
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, RedirectResponse

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

router = APIRouter(include_in_schema=False)


@router.get("/")
def index():
    return RedirectResponse(url="/login")


@router.get("/register")
def register_page():
    return FileResponse(STATIC_DIR / "register.html")


@router.get("/login")
def login_page():
    return FileResponse(STATIC_DIR / "login.html")


@router.get("/dashboard")
def dashboard_page():
    return FileResponse(STATIC_DIR / "dashboard.html")


@router.get("/profile")
def profile_page():
    return FileResponse(STATIC_DIR / "profile.html")
