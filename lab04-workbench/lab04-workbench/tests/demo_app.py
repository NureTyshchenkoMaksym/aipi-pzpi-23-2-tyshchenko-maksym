"""Run with PYTHONPATH=. uv run streamlit run tests/demo_app.py."""
import os
from pathlib import Path
os.environ["WORKBENCH_MODE"]="demo"
exec(compile((Path(__file__).resolve().parents[1]/"streamlit_app.py").read_text(encoding="utf-8"),"streamlit_app.py","exec"))
