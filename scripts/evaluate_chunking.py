#!/usr/bin/env python
"""Controlled chunking experiment (DEV queries only; there is deliberately NO --final / test option).

    python scripts/evaluate_chunking.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

Arms (see ai/chunking/config.py PRESETS): A0 full passage | S1,S2 sentence-aware | R1,R2 recursive.
Modes: dense | hybrid-pbm25 (BM25 over whole passages) | hybrid-cbm25 (BM25 over chunks, aggregated by parent).
Everything is written OUTSIDE the repository (default: %TEMP%/dalil_chunking). No Qdrant is touched: indexes live in memory.
"""
import argparse, hashlib, json, statistics, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.chunking.chunkers import Chunker, chunk_corpus
from ai.chunking.config import PRESETS
from ai.chunking.tokens import FakeTokenCounter, SentenceTransformerCounter
from ai.evaluation.chunk_metrics import (chunk_stats, duplicate_parent_rate, latency_summary, length_bucket, mean_rows,
                                         paired_bootstrap, per_query)
from ai.evaluation.runner import select_queries
from ai.pipeline.indexing.indexer import index_chunks, index_passages
from ai.pipeline.io import make_embedder, read_passages, read_queries
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.preprocessing.cleaning import strip_for_embedding
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.chunk_retriever import HybridParentRetriever, ParentAggregatingRetriever
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import NumpyVectorStore
from mlops.tracking.tracker import log_run

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", required=True, help="model id, or 'hashing' for an OFFLINE SMOKE TEST only")
ap.add_argument("--tokenizer", choices=["auto", "fake"], default="auto", help="'fake' = offline smoke tests only")
ap.add_argument("--configs", default="A0,S1,S2,R1,R2")
ap.add_argument("--modes", default="dense,hybrid-pbm25,hybrid-cbm25")
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--out-dir", default=str(Path(tempfile.gettempdir()) / "dalil_chunking"))
ap.add_argument("--top-k", type=int, default=10)
ap.add_argument("--dense-k", type=int, default=50); ap.add_argument("--sparse-k", type=int, default=50)
ap.add_argument("--rrf-k", type=int, default=60)
ap.add_argument("--warmup", type=int, default=20)
ap.add_argument("--timing-passes", type=int, default=3)
ap.add_argument("--bootstrap", type=int, default=1000)
ap.add_argument("--max-queries", type=int, default=0, help="smoke tests only")
ap.add_argument("--no-regression-check", action="store_true")
ap.add_argument("--mlflow", action="store_true")
a = ap.parse_args()

out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
KS = tuple(k for k in (1, 3, 5, 10) if k <= a.top_k)
if 5 not in KS:
    sys.exit("--top-k must be >= 5")


# ----------------------------------------------------------------------------------------------- embedding cache
class CachedEmbedder:
    """Disk cache keyed by (model, prefixes, kind, text) so every arm re-uses identical vectors; used for QUALITY
    metrics only. Query-embedding latency is measured separately with the REAL embedder."""

    def __init__(self, base, path: Path):
        import numpy as np
        self._np, self.base, self.path = np, base, path
        self.model_id, self.dim = base.model_id, base.dim
        self.salt = f"{base.model_id}|{getattr(base, '_qp', '')}|{getattr(base, '_pp', '')}"
        self.mem: dict[str, list[float]] = {}
        if path.exists():
            z = np.load(path, allow_pickle=False)
            self.mem = {k: list(map(float, v)) for k, v in zip(z["keys"].tolist(), z["mat"])}
        self.hits = self.misses = 0

    def _key(self, kind, text):
        return hashlib.sha1(f"{kind}\x00{self.salt}\x00{text}".encode()).hexdigest()

    def _enc(self, kind, texts, fn):
        keys = [self._key(kind, t) for t in texts]
        todo = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in self.mem]
        for i in range(0, len(todo), 256):
            part = todo[i:i + 256]
            for (k, _), v in zip(part, fn([t for _, t in part])):
                self.mem[k] = v
            self.misses += len(part)
        self.hits += len(texts) - len(todo)
        return [self.mem[k] for k in keys]

    def encode(self, texts):
        return self._enc("p", list(texts), self.base.encode)

    def encode_queries(self, texts):
        return self._enc("q", list(texts), getattr(self.base, "encode_queries", self.base.encode))

    def save(self):
        keys = list(self.mem)
        self._np.savez_compressed(self.path, keys=self._np.array(keys), mat=self._np.asarray([self.mem[k] for k in keys], dtype="float32"))


# ----------------------------------------------------------------------------------------------- setup
passages, queries = read_passages(a.passages), read_queries(a.queries)
qs = select_queries(queries, "dev")                      # the ONLY split this script can load
assert qs and all(q.split == "train" for q in qs), "test-split leakage guard"
if a.max_queries:
    qs = qs[: a.max_queries]
qid_digest = hashlib.sha256("\n".join(sorted(q.query_id for q in qs)).encode()).hexdigest()[:16]
half = ["A" if int(hashlib.sha256(f"adip-chunk-half-v1|{q.query_id}".encode()).hexdigest(), 16) % 2 == 0 else "B" for q in qs]

emb_real = make_embedder(a.embedder)
if a.tokenizer == "fake" or a.embedder == "hashing":
    counter = FakeTokenCounter()
    tok_info = {"fake_tokenizer": True, "max_seq_length": counter.max_seq_length, "num_special_tokens": counter.num_special}
else:
    counter = SentenceTransformerCounter(emb_real._m)
    tok_info = counter.info()
print("[tokenizer]", json.dumps(tok_info))
limit = counter.max_seq_length - counter.num_special

norm_cfg = NormalizationConfig()
embed_text = lambda s: normalize_arabic(strip_for_embedding(s), norm_cfg)
cache_name = hashlib.sha1(f"{emb_real.model_id}".encode()).hexdigest()[:10]
cached = CachedEmbedder(emb_real, out / f"embcache_{cache_name}.npz")
by_id = {p.passage_id: p for p in passages}
full_tokens = {p.passage_id: counter.count(p.normalized_text) for p in passages}
cfg_names = [c.strip() for c in a.configs.split(",") if c.strip()]
modes = [m.strip() for m in a.modes.split(",") if m.strip()]
cached.encode_queries([normalize_arabic(q.query, norm_cfg) for q in qs])      # one batch for all dev queries

# query-embedding latency with the REAL (uncached) embedder, batch size 1 as in production; reused by every arm
enc_q = getattr(emb_real, "encode_queries", emb_real.encode)
nq = [normalize_arabic(q.query, norm_cfg) for q in qs]
for t in nq[: a.warmup]:
    enc_q([t])
embed_s = [[] for _ in qs]
for _ in range(a.timing_passes):
    for i, t in enumerate(nq):
        t0 = time.perf_counter(); enc_q([t]); embed_s[i].append(time.perf_counter() - t0)
embed_med = [statistics.median(x) for x in embed_s]

bm_passage = BM25Index([p.passage_id for p in passages], [p.normalized_text for p in passages])

runs: dict[tuple[str, str], dict] = {}
chunk_info: dict[str, dict] = {}
for name in cfg_names:
    cfg = PRESETS[name]
    chunker = Chunker(cfg, counter, embed_text)
    chunks, cstats = chunk_corpus(passages, chunker)
    store = NumpyVectorStore()
    manifest = index_chunks(chunks, cached, store)
    cs = chunk_stats(chunks, len(passages), counter.max_seq_length, cfg.min_tokens, counter.num_special)
    chunk_info[name] = {"config": cfg.__dict__, "chunking_version": chunker.version, "chunk_stats": cs,
                        "chunker_stats": cstats, "index_manifest": manifest.to_dict()}
    print(f"[{name}] {cs['chunks']} chunks / {cs['parents']} parents, avg tok {cs['avg_tokens_per_chunk']:.1f}, "
          f"truncated {cs['pct_truncated']:.1%}, hard splits {cs['hard_split_chunks']}")
    dense = ParentAggregatingRetriever(cached, store, top_k=a.top_k, fetch_k=max(50, a.dense_k))
    chunk_parent = {c.chunk_id: c.passage_id for c in chunks}
    for mode in modes:
        if mode == "dense":
            fn = dense.retrieve_ids
        elif mode == "hybrid-pbm25":
            fn = HybridParentRetriever(dense, bm_passage, None, a.top_k, a.dense_k, a.sparse_k, a.rrf_k).retrieve_ids
        elif mode == "hybrid-cbm25":
            if name == "A0":
                continue                                   # identical to hybrid-pbm25 by construction
            bmc = BM25Index([c.chunk_id for c in chunks], [c.normalized_text for c in chunks])
            fn = HybridParentRetriever(dense, bmc, chunk_parent, a.top_k, a.dense_k, a.sparse_k, a.rrf_k).retrieve_ids
        else:
            sys.exit(f"unknown mode {mode}")
        for q in qs[: a.warmup]:
            fn(q.query)
        rankings = [fn(q.query) for q in qs]
        rows = [per_query(r.parents, q.relevant_passage_ids, KS) for r, q in zip(rankings, qs)]
        retr_s = [[] for _ in qs]
        for _ in range(a.timing_passes):
            for i, q in enumerate(qs):
                t0 = time.perf_counter(); fn(q.query); retr_s[i].append(time.perf_counter() - t0)
        retr_med = [statistics.median(x) for x in retr_s]
        runs[(name, mode)] = {
            "rows": rows, "rankings": [r.parents for r in rankings], "scores": [r.scores for r in rankings],
            "overall": mean_rows(rows),
            "short_list_rate": sum(r.short_list for r in rankings) / len(rankings),
            "duplicate_parent": duplicate_parent_rate([r.raw_top_parents for r in rankings], 5),
            "latency_total": latency_summary([e + r for e, r in zip(embed_med, retr_med)]),
            "latency_retrieval_only": latency_summary(retr_med),
            "latency_query_embedding": latency_summary(embed_med),
            "total_s": [e + r for e, r in zip(embed_med, retr_med)]}
        print(f"  {name}/{mode}: R@5 {runs[(name, mode)]['overall']['recall@5']:.4f} "
              f"MRR@5 {runs[(name, mode)]['overall']['mrr@5']:.4f} NDCG@5 {runs[(name, mode)]['overall']['ndcg@5']:.4f} "
              f"p95 {runs[(name, mode)]['latency_total']['p95_ms']:.1f} ms")

# ----------------------------------------------------------------------------------------------- regression gate
regression = None
if "A0" in cfg_names and "dense" in modes and not a.no_regression_check:
    st = NumpyVectorStore(); index_passages(passages, cached, st)
    base = Retriever(cached, st, top_k=a.top_k)
    def tie_groups(ids, scores):                      # [(frozenset of ids sharing one score), ...] in rank order
        groups, cur, last = [], [], None
        for pid, sc in zip(ids, scores):
            key = round(sc, 6)
            if last is not None and key != last:
                groups.append(frozenset(cur)); cur = []
            cur.append(pid); last = key
        if cur:
            groups.append(frozenset(cur))
        return groups

    strict, beyond_ties = [], []
    for q, rk, sc in zip(qs, runs[("A0", "dense")]["rankings"], runs[("A0", "dense")]["scores"]):
        old_hits = base.retrieve(q.query)
        old_ids = [h.passage_id for h in old_hits]
        if old_ids != rk:
            strict.append(q.query_id)
            # the last group may be cut at top_k, so compare only complete groups
            og, ng = tie_groups(old_ids, [h.score for h in old_hits]), tie_groups(rk, sc)
            if og[:-1] != ng[:-1] or not (og[-1] & ng[-1]):
                beyond_ties.append(q.query_id)
    diff = strict
    regression = {"queries": len(qs), "mismatching_queries_strict": len(strict), "mismatching_beyond_exact_score_ties": len(beyond_ties),
                  "examples_beyond_ties": beyond_ties[:5],
                  "note": "strict mismatches caused only by ordering of exactly-tied scores are expected (vector-store key order differs)"}
    print("[regression] A0/dense vs existing Retriever+index_passages:", regression)

# ----------------------------------------------------------------------------------------------- strata and groups
def gold_bucket(q):
    return length_bucket(max(full_tokens.get(p, 0) for p in q.relevant_passage_ids), limit)


buckets = [gold_bucket(q) for q in qs]
for r in runs.values():
    strata = {}
    for dim_name, labels in (("gold_length", buckets), ("dialect", [q.dialect for q in qs]), ("complexity", [q.complexity for q in qs])):
        for lab in sorted({l for l in labels if l is not None}):
            sel = [row for row, l in zip(r["rows"], labels) if l == lab]
            strata[f"{dim_name}={lab}"] = {"n": len(sel), "recall@5": mean_rows(sel)["recall@5"], "mrr@5": mean_rows(sel)["mrr@5"],
                                           "ndcg@5": mean_rows(sel)["ndcg@5"]}
    r["strata"] = strata

# ----------------------------------------------------------------------------------------------- paired comparisons
def baseline_key(name, mode):
    return ("A0", "hybrid-pbm25" if mode == "hybrid-cbm25" else mode)


def boot(base_rows, rows, metric, idx):
    return paired_bootstrap([base_rows[i][metric] for i in idx], [rows[i][metric] for i in idx], a.bootstrap)


subsets = {"all": list(range(len(qs))), "A": [i for i, h in enumerate(half) if h == "A"], "B": [i for i, h in enumerate(half) if h == "B"]}
comparisons, decisions = {}, {}
for (name, mode), r in runs.items():
    bk = baseline_key(name, mode)
    if name == "A0" or bk not in runs:
        continue
    b = runs[bk]
    comp = {m: {s: boot(b["rows"], r["rows"], m, idx) for s, idx in subsets.items()} for m in ("recall@5", "ndcg@5", "mrr@5")}
    comparisons[f"{name}/{mode}"] = comp
    reasons = []
    ok_sel = comp["recall@5"]["A"]["ci_low"] > 0
    ok_conf = comp["recall@5"]["B"]["mean_delta"] > 0
    ok_ndcg = comp["ndcg@5"]["all"]["ci_high"] >= 0
    cs = chunk_info[name]["chunk_stats"]
    ok_trunc = cs["pct_truncated"] <= 0.01
    worst = 0.0
    for k, v in r["strata"].items():
        bv = b["strata"].get(k)
        if bv and v["n"] >= 30 and bv["n"] >= 30 and k.split("=")[0] in ("dialect", "complexity"):
            worst = min(worst, v["recall@5"] - bv["recall@5"])
    ok_groups = worst >= -0.03
    ok_lat = r["latency_total"]["p95_ms"] <= 1.5 * b["latency_total"]["p95_ms"]
    for flag, text in ((ok_sel, "recall@5 CI lower bound > 0 on half A"), (ok_conf, "recall@5 delta > 0 on half B"),
                       (ok_ndcg, "NDCG@5 not significantly worse"), (ok_trunc, "truncated chunks <= 1%"),
                       (ok_groups, "no dialect/complexity group drops > 3pp"), (ok_lat, "p95 latency <= 1.5x baseline")):
        reasons.append(("PASS " if flag else "FAIL ") + text)
    decisions[f"{name}/{mode}"] = {"passes_all": all([ok_sel, ok_conf, ok_ndcg, ok_trunc, ok_groups, ok_lat]), "criteria": reasons,
                                   "worst_group_recall5_delta": worst}
size_sensitive = {}
for strat, pair in (("sentence", ("S1", "S2")), ("recursive", ("R1", "R2"))):
    for mode in modes:
        k1, k2 = f"{pair[0]}/{mode}", f"{pair[1]}/{mode}"
        if k1 in decisions and k2 in decisions:
            size_sensitive[f"{strat}/{mode}"] = decisions[k1]["passes_all"] != decisions[k2]["passes_all"]

# ----------------------------------------------------------------------------------------------- outputs
report = {"embedder": a.embedder, "tokenizer": tok_info, "dev_queries": len(qs), "dev_query_ids_digest": qid_digest,
          "half_sizes": {"A": len(subsets["A"]), "B": len(subsets["B"])}, "ks": KS, "cache": {"hits": cached.hits, "misses": cached.misses},
          "regression_check": regression, "chunk_info": chunk_info,
          "runs": {f"{n}/{m}": {k: v for k, v in r.items() if k not in ("rows", "rankings", "total_s")} for (n, m), r in runs.items()},
          "comparisons_vs_baseline": comparisons, "decision_helper": decisions, "size_sensitive": size_sensitive,
          "note": "decision_helper only applies the pre-registered criteria; it makes no claim until a human reviews the numbers."}
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
(out / "per_query_rankings.json").write_text(json.dumps({f"{n}/{m}": r["rankings"] for (n, m), r in runs.items()}), encoding="utf-8")

hdr = "| run | R@5 | MRR@5 | NDCG@5 | P@5 | mean ms | p50 ms | p95 ms | avg tok/chunk | chunks/parent | %trunc | dup slot waste |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n"
lines = []
for (n, m), r in runs.items():
    o, L, cs = r["overall"], r["latency_total"], chunk_info[n]["chunk_stats"]
    lines.append(f"| {n}/{m} | {o['recall@5']:.4f} | {o['mrr@5']:.4f} | {o['ndcg@5']:.4f} | {o['precision@5']:.4f} | {L['mean_ms']:.1f} | "
                 f"{L['p50_ms']:.1f} | {L['p95_ms']:.1f} | {cs['avg_tokens_per_chunk']:.1f} | {cs['avg_chunks_per_parent']:.2f} | "
                 f"{cs['pct_truncated']:.1%} | {r['duplicate_parent']['slot_waste']:.1%} |")
(out / "summary.md").write_text(f"# Chunking experiment (dev only, {len(qs)} queries, digest {qid_digest})\n\n{hdr}" + "\n".join(lines) + "\n", encoding="utf-8")
for (n, m), r in runs.items():
    log_run("chunking-eval", {"config": n, "mode": m, "embedder": a.embedder, "chunking_version": chunk_info[n]["chunking_version"],
                              "dev_query_ids_digest": qid_digest},
            {**{k: v for k, v in r["overall"].items() if isinstance(v, float)}, "p95_total_ms": r["latency_total"]["p95_ms"]},
            out_dir=str(out / "records"), use_mlflow=a.mlflow)
cached.save()
print(f"\nwrote {out / 'report.json'} and {out / 'summary.md'}")
print((out / "summary.md").read_text(encoding="utf-8"))
for k, d in decisions.items():
    print(k, "ALL CRITERIA MET" if d["passes_all"] else "not all criteria met", "|", "; ".join(d["criteria"]))
