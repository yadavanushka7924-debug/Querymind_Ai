"""Vercel Serverless Function entry point for QueryMind AI FastAPI Backend."""
import os
import sys
from pathlib import Path

# Add backend directory to sys.path so modules can be imported directly
current_dir = Path(__file__).resolve().parent
backend_dir = current_dir.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from main import app
