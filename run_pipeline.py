"""Convenience entrypoint for the portfolio-scale pipeline and summary."""
from src.ai_summary import build_summary
from src.pipeline import run_pipeline


if __name__ == "__main__":
    run_pipeline()
    print(build_summary())
