#!/usr/bin/env python
"""python scripts/quality_gate.py REPORT.json [BASELINE.json]  -> exit 1 on regression."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.gate import check_gate
rep = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
ok, msgs = check_gate(rep["metrics"], sys.argv[2] if len(sys.argv) > 2 else "mlops/baselines/retrieval_baseline.json")
print("\n".join(msgs) or "gate passed"); sys.exit(0 if ok else 1)
