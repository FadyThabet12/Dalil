"""Configuration for Mario's work — Dataset Engineering & Arabic Preprocessing (Project 7, RAG).

Team roles (RAG project):
- Mario      : Dataset Engineering & Arabic Preprocessing  (this folder)
- Maher      : Embeddings & Vector Database (Qdrant)
- Madonna    : Retrieval & Context Engineering
- Fady       : LLM Generation, Evaluation & RAG Integration

Workflow (Mario -> Maher -> Madonna -> Fady):
    ArabicRAGB -> Cleaning/Preprocessing -> Passages
                                                -> Embeddings -> Fixed Vector Index (Maher)
                                                                -> Retrieval + Context (Madonna)
                                                                -> LLM Answer + Citations (Fady)
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
NOTEBOOKS_DIR = ROOT / "notebooks"
REPORTS_DIR = ROOT / "reports"
DOCS_DIR = ROOT / "docs"
TESTS_DIR = ROOT / "tests"

# ---------------------------------------------------------------------------
# ArabicRAGB dataset configuration (Hugging Face)
# ---------------------------------------------------------------------------
# The exact Hugging Face dataset id should be confirmed by the team. It is kept
# configurable so the pipeline works once the correct id is known.
HF_DATASET_ID = "HeshamHaroon/ArabicRAGB"     # real Hugging Face dataset id
HF_DATASET_SPLIT = "train"                    # split to load
HF_DATASET_CONFIG = None                      # e.g. "default" or None

# Expected column names in ArabicRAGB (verified during exploration).
# These are used to map the raw dataset into the unified passage schema.
TEXT_COLUMN_CANDIDATES = ("passage", "text", "content", "body", "context", "paragraph")
ID_COLUMN_CANDIDATES = ("id", "passage_id", "doc_id", "pid", "passageId")
TITLE_COLUMN_CANDIDATES = ("title", "heading", "subject")
METADATA_COLUMN_CANDIDATES = ("source", "url", "domain", "category", "language")

# ---------------------------------------------------------------------------
# Arabic preprocessing flags
# ---------------------------------------------------------------------------
NORMALIZE_ALEF = True        # إ أ آ ا -> ا
NORMALIZE_YA = False          # ى -> ي   (alif maqsura -> ya, where appropriate)
REMOVE_TATWEEL = True        # remove ـ
NORMALIZE_DIACRITICS = False # optional: remove Arabic harakat (tashkeel)
CLEAN_WHITESPACE = True      # collapse spaces, trim
PRESERVE_ORIGINAL = True     # always keep the original untouched text

# Output file names
PROCESSED_JSONL = "arabicragb_processed.jsonl"
PROCESSED_CSV = "arabicragb_processed.csv"
STATISTICS_JSON = "dataset_statistics.json"

# Fallback sample used when Hugging Face is unavailable (offline / no `datasets`).
# Representative Arabic passages so the pipeline is runnable and demonstrable.
SAMPLE_PASSAGES = [
    {
        "id": "sample_001",
        "text": "القاهرة هي عاصمة جمهورية مصر العربية وأكبر مدنها من حيث عدد السكان والسكان.",
        "title": "القاهرة",
        "source": "sample",
        "domain": "geography",
        "language": "ar",
    },
    {
        "id": "sample_002",
        "text": "تعتبر اللغة العربية واحدة من أكثر اللغات تحدثا في العالم، ويتم التحدث بها في العديد من الدول العربية.",
        "title": "اللغة العربية",
        "source": "sample",
        "domain": "language",
        "language": "ar",
    },
    {
        "id": "sample_003",
        "text": "نهر النيل هو أطول أنهار العالم، ويمتد عبر عدة دول إفريقية قبل أن يصب في البحر الأبيض المتوسط.",
        "title": "نهر النيل",
        "source": "sample",
        "domain": "geography",
        "language": "ar",
    },
    {
        "id": "sample_004",
        "text": "الم Bibliotheca Alexandrina هي مكتبة كبيرة تقع في مدينة الإسكندرية وتعتبر إحياءً لمكتبة الإسكندرية القديمة.",
        "title": "مكتبة الإسكندرية",
        "source": "sample",
        "domain": "culture",
        "language": "ar",
    },
    {
        "id": "sample_005",
        "text": "الصحراء الكبرى تمتد عبر شمال إفريقيا وتعتبر أكبر صحراء حارة في العالم.",
        "title": "الصحراء الكبرى",
        "source": "sample",
        "domain": "geography",
        "language": "ar",
    },
    {
        "id": "sample_006",
        "text": "تُعدُّ الجامعة الأزهرية واحدة من أقدم الجامعات في العالم ومركزا علميا دينيا مهما للمسلمين.",
        "title": "الأزهر",
        "source": "sample",
        "domain": "education",
        "language": "ar",
    },
    {
        "id": "sample_007",
        "text": "مدينة Petra، المعروفة أيضا باسم المدينة الوردية، تقع في الأردن وهي من عجائب الدنيا السبع الجديدة.",
        "title": "بتراء",
        "source": "sample",
        "domain": "tourism",
        "language": "ar",
    },
    {
        "id": "sample_008",
        "text": "الكعبة المشرفة تقع في مكة المكرمة داخل المسجد الحرام وهي قبله المسلمين في prayer.",
        "title": "الكعبة",
        "source": "sample",
        "domain": "religion",
        "language": "ar",
    },
    {
        "id": "sample_009",
        "text": "تُصنَّف trabajo، البحث العلمي、الصناعات.     mixed   symbols   test   passage  ..",
        "title": "noise sample",
        "source": "sample",
        "domain": "noise",
        "language": "ar",
    },
    {
        "id": "sample_010",
        "text": "",
        "title": "empty",
        "source": "sample",
        "domain": "edge-case",
        "language": "ar",
    },
    {
        "id": "sample_001",
        "text": "القاهرة هي عاصمة جمهورية مصر العربية وأكبر مدنها من حيث عدد السكان والسكان.",
        "title": "القاهرة",
        "source": "sample",
        "domain": "geography",
        "language": "ar",
    },
]
