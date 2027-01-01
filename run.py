"""Run the full AirtelNigeriaExperience pipeline end to end."""
import subprocess
import sys
from pathlib import Path
SRC = Path(__file__).resolve().parent / "src"
STEPS = ["public_data", "generate_data", "plan", "sql_pipeline", "export_web", "build_pptx", "build_pdf", "build_pbip", "capture"]
for s in STEPS:  # plan.py runs analytics and models first
    print(f"== {s}"); subprocess.run([sys.executable, f"{s}.py"], cwd=SRC, check=True)
subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=SRC.parent, check=True)
