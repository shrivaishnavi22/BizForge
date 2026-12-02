"""Database package for BizForge AI."""
from app.db.base import DatabaseAdapter
from app.db.manager import db_manager

__all__ = ["DatabaseAdapter", "db_manager"]

