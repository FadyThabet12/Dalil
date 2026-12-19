# خط الإنتاج (CI/CD + DVC + MLflow + GitHub Actions)

> **تنبيه صريح:** كل الملفات هنا كُتبت بدون إمكانية تشغيل Docker أو GitHub أو DVC أو MLflow في بيئة البناء، فلم تُجرَّب.
> فحصتُ فقط أن ملفات YAML سليمة الصياغة وأن منطق ترقية الفهرس يعمل في اختبارات الوحدة. توقّع تعديلات صغيرة عند أول تشغيل.

## 1. الصورة الكاملة

```mermaid
flowchart LR
  subgraph الكود
    PR[Pull Request] --> CI[CI: lint + اختبارات + frontend + security]
    CI --> M[دمج في main] --> TAG[وسم v1.0.0]
    TAG --> B[بناء صور Docker + فحص Trivy] --> S[Staging تلقائي + smoke test /ready] --> A{موافقة يدوية} --> P[Production]
    P -. فشل .-> RB[workflow: rollback إلى وسم سابق]
  end
  subgraph البيانات_والفهرس
    D[تغيير params.yaml أو الكود] --> R[dvc repro: بناء المجموعة → فهرسة مجموعة جديدة → تقييم]
    R --> ML[MLflow: تسجيل التجربة] --> G{بوابة الجودة + فحص الفهرس العميق}
    G -->|نجاح| AL[تبديل alias: arabicragb_live → المجموعة الجديدة]
    G -->|فشل| X[لا تغيير في الإنتاج]
    AL -. مشكلة .-> RB2[تراجع: alias → المجموعة السابقة]
  end
```
فكرة أساسية: **تحديث الكود** و**تحديث الفهرس/البيانات** مساران منفصلان. الخلفية تقرأ دائماً من alias اسمه `arabicragb_live`،
فيمكن تبديل الفهرس بلا إعادة نشر الكود، ويمكن التراجع في ثوانٍ لأن المجموعة القديمة لا تُحذف تلقائياً.

## 2. هل أستخدم هذه الأدوات في هذا المشروع؟
| الأداة | نعم/لا | لماذا وكيف |
|---|---|---|
| GitHub Actions | **نعم** | تشغّل الاختبارات والبناء والنشر. الملفات في `.github/workflows/` (CI قائم + release/rollback/data-pipeline/security). |
| CI | **نعم** | كل Pull Request: ruff، اختبارات AI والخلفية، frontend، فحص الأسرار والثغرات. |
| CD | **نعم** | وسم `v*.*.*` → بناء صور → Staging → موافقة → Production. |
| DVC | **نعم، بحدود** | يوثّق خط البيانات (`dvc.yaml`) والمعاملات (`params.yaml`) ومخرجات المعالجة والمقاييس. المجموعة الأصلية على Hugging Face بنسخة مثبتة، فلا تُخزَّن في Git. قاعدة Qdrant **ليست** مُتتبَّعة بـ DVC (أثر جانبي خارجي)؛ يُتتبَّع الـ manifest فقط. |
| MLflow | **نعم، للتجارب** | لا يوجد نموذج مُدرَّب عندكم (نماذج التضمين جاهزة)، فلا حاجة لـ Model Registry. نستخدمه لمقارنة التجارب: نموذج التضمين، dense/hybrid، reranker، إلخ. |

## 3. الإعداد خطوة بخطوة

### أ) GitHub Actions
1. ارفع المشروع إلى GitHub (مستودع خاص يفضّل).
2. Settings → Environments: أنشئ `staging` و`production`، وفي `production` فعّل **Required reviewers** (هذه هي الموافقة اليدوية).
3. أضف Secrets لكل Environment: `DEPLOY_HOST` `DEPLOY_USER` `DEPLOY_SSH_KEY` `DEPLOY_PATH` `PUBLIC_URL`.
4. على السيرفر: ثبّت Docker، وانسخ `.env` الإنتاجي في `DEPLOY_PATH` (لا يُرفع إلى Git أبداً) مع `ENVIRONMENT=production`.
5. أول إصدار: `git tag v0.1.0 && git push origin v0.1.0`، وراقب تبويب Actions.
6. تراجع: Actions → **rollback** → Run workflow → أدخل وسماً سابقاً.

### ب) DVC
```bash
pip install "dvc[s3]"          # أو dvc[gdrive] أو DagsHub
dvc init
dvc remote add -d storage s3://<bucket>/adip     # التخزين البعيد للبيانات والمخرجات
# ضع revision في params.yaml (من scripts/inspect_dataset.py)
dvc repro                       # يشغّل: build_corpus ← index ← eval_retrieval
git add dvc.yaml dvc.lock params.yaml .dvc .gitignore mlops/reports/retrieval_dev_latest.json
dvc push
```
تجربة بديلة دون لمس التشغيل الرئيسي: `dvc exp run -S eval.mode=hybrid -S "eval.extra_args=--stem"` ثم `dvc exp show` و`dvc metrics diff`.

### ج) MLflow
```bash
docker compose --profile mlops up -d mlflow          # الواجهة: http://localhost:5000
export MLFLOW_TRACKING_URI=http://localhost:5000     # PowerShell: $env:MLFLOW_TRACKING_URI="http://localhost:5000"
python scripts/evaluate_retrieval.py --embedder <model> --mode hybrid
```
كل تشغيل يسجَّل بمعاملاته (نسخة البيانات، النموذج، النمط، top-k، hash المجموعة، git commit) ومقاييسه. قارن التشغيلات من الواجهة.
بدون `MLFLOW_TRACKING_URI` يُسجَّل محلياً في `./mlruns`، وإن لم تكن mlflow مثبتة يُكتب JSON في `mlops/experiments/`.

### د) ترقية الفهرس إلى الإنتاج (Blue/Green)
```bash
python scripts/index_corpus.py --embedder <model> --collection auto      # يبني مجموعة جديدة باسم يحمل النسخة (لا يلمس الحالية)
python scripts/evaluate_retrieval.py --embedder <model> --mode <mode> --latest-path mlops/reports/retrieval_dev_latest.json
python scripts/promote_index.py --alias arabicragb_live --collection <الاسم_الجديد>
# يرفض الترقية إذا: فشل الفحص العميق للفهرس، أو لم تُحقق البوابة baseline، أو لا يوجد baseline مقاس
python scripts/promote_index.py --alias arabicragb_live --rollback-to <المجموعة_السابقة>    # تراجع
```
أول مرة: أنشئ `mlops/baselines/retrieval_baseline.json` من **نتيجة حقيقية** مقبولة، بالشكل `{"metrics": {"recall@10": 0.0}}` بقيمك المقاسة.

## 4. بوابات الجودة (Quality Gates)
| البوابة | أين | ماذا تمنع |
|---|---|---|
| ruff + اختبارات + frontend | كل PR | كود مكسور |
| gitleaks / pip-audit / npm audit | PR + أسبوعياً | أسرار مسرّبة وثغرات تبعيات |
| Trivy (CRITICAL) | قبل النشر | صور بثغرات حرجة |
| `/ready` smoke test | بعد كل نشر | نشر لا يعمل (قاعدة بيانات/فهرس/LLM) |
| موافقة يدوية | قبل Production | نشر غير مقصود |
| `validate_index_deep` + `quality_gate` | قبل تبديل alias | فهرس تالف أو تراجع في الجودة |

## 5. الأسرار المطلوبة
`DEPLOY_*` (للنشر) · `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` (لـ DVC على S3) · `MLFLOW_TRACKING_URI` · على السيرفر فقط: `LLM_API_KEY` `JWT_SECRET` `POSTGRES_PASSWORD` `METRICS_TOKEN`. لا تضع مفتاح LLM في GitHub إلا إذا شغّلت تقييم التوليد هناك.

## 6. ما ينقص قبل أن تسميه "إنتاج" فعلاً
نسخ احتياطي لـ PostgreSQL وsnapshots لـ Qdrant، TLS وdomain، تنبيهات Prometheus، اختبارات تكامل/E2E (workflow التكامل ما زال فيه TODO)، lock files للتبعيات، وتشغيل أول baseline حقيقي. راجع `docs/weaknesses-and-fixes.md`.
