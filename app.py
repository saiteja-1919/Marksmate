"""Production entrypoint for MarksMate.
Run with: streamlit run app.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
from frontend.app import main

if __name__ == "__main__":
    main()
