"""Shared objects that several files need (kept here to avoid circular imports)."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()