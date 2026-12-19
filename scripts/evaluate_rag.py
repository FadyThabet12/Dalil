#!/usr/bin/env python
"""End-to-end golden-set evaluation with the PRODUCTION engine (real LLM calls, costs money): gate + prompt + citations +
grounding. Logs to MLflow/JSON and writes a never-overwritten report.   Needs .env (LLM_*, QDRANT_*) and a built index."""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.rag_eval import evaluate_golden
from ai.observability.tracer import Tracer
from ai.orchestration.factory import from_env
from mlops.tracking.tracker import log_run

ap = argparse.ArgumentParser()
ap.add_argument("--golden", default="data/evaluation/golden.jsonl"); ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--out-dir", default="mlops/reports"); ap.add_argument("--no-mlflow", action="store_true")
a = ap.parse_args()
orch, info = from_env(tracer=Tracer())
orch.cache = None                                            # measure real behaviour, not cache hits
items = [json.loads(l) for l in Path(a.golden).read_text(encoding="utf-8").splitlines() if l.strip()]
items = items[: a.limit] if a.limit else items
m = evaluate_golden(orch, items)
rec = log_run("rag-eval", {**{k: str(v) for k, v in info.items()}, "n": len(items)}, {k: v for k, v in m.items() if isinstance(v, (int, float))}, use_mlflow=not a.no_mlflow)
rec["by_dialect"] = m["answer_rate_by_dialect"]
out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
rec["experiment_id"] = "rag_eval_" + time.strftime("%Y%m%dT%H%M%S")
(out / f"{rec['experiment_id']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
(out / "rag_eval_latest.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(m, ensure_ascii=False, indent=2))
