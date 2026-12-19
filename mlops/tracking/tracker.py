"""Experiment tracking: MLflow when installed, JSON file fallback otherwise. Always records git SHA."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return "unknown"


def log_run(experiment: str, params: dict, metrics: dict, out_dir: str = "mlops/experiments",
            artifacts: list[str] | None = None, use_mlflow: bool = True) -> dict:
    record = {"experiment": experiment, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "git_commit": git_sha(), "params": params, "metrics": metrics}
    if use_mlflow:
        try:
            import mlflow
            mlflow.set_experiment(experiment)
            with mlflow.start_run():
                mlflow.log_params({k: str(v) for k, v in {**params, "git_commit": record["git_commit"]}.items()})
                mlflow.log_metrics({k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))})
                for a in artifacts or []: mlflow.log_artifact(a)
            record["tracked_in"] = "mlflow"
        except ImportError:
            record["tracked_in"] = "json_fallback (mlflow not installed)"
    else:
        record["tracked_in"] = "json"
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True)
    (d / f"{experiment}-{int(time.time() * 1000)}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record
