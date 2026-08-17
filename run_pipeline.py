"""Convenience entrypoint: generate synthetic data, build the warehouse, and print AI/local summary."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


if __name__ == "__main__":
    run("src/generate_data.py", "--skus", "30000", "--days", "14", "--orders-per-day", "35000")
    run("src/build_warehouse.py")
    run("src/ai_summary.py")
