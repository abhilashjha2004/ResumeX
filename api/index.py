"""Vercel serverless entry point exposing the FastAPI ASGI application."""

from backend.main import app

__all__ = ["app"]
