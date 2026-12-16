import os
import json
import time
import csv
import requests
from pypdf import PdfReader

# ==========================================
# 1. CONFIGURATION
# ==========================================
LM_STUDIO_BASE = "http://localhost:1235/v1"
CHAT_URL = f"{LM_STUDIO_BASE}/chat/completions"
MODELS_URL = f"{LM_STUDIO_BASE}/models"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "Input_Docs")
OUTPUT_DIR = os.path.join(BASE_DIR, "Output_Reports")

REQUIRED_FIELDS = [
    "document_id",
    "entity_name",
    "document_date",
    "line_item_summary",
    "total_amount_usd",
    "tax_deductible",
]

# ==========================================
# 2. AUTO-FETCH MODEL IDS FROM LM STUDIO
# ==========================================
def get_downloaded_qwen_models():
    """Asks LM Studio's local server for all downloaded Qwen model IDs."""
    try:
        response = requests.get(MODELS_URL, timeout=10)
        response.raise_for_status()
        all_models = response.json().get("data", [])
    except Exception as e:
        raise RuntimeError(
            "Could not connect to LM Studio on port 1235. Make sure LM Studio is open, "
            "go to the Developer tab (</>), and toggle 'Status: Running' ON."
        ) from e

    # Filter for your Qwen models (ignores embedding models if any exist)
    qwen_ids = [
        m["id"] for m in all_models
        if "qwen" in m["id"].lower() and "embed" not in m["id"].lower()
    ]

    if not qwen_ids:
        raise RuntimeError(
            f"Connected to LM Studio, but found no Qwen models. Available IDs: {[m['id'] for m in all_models]}"
        )

    print("Auto-detected these exact Model IDs from LM Studio:")
    for mid in qwen_ids:
        print(f"  - {mid}")
    return qwen_ids


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================
def ask_local_model(model_id, system_prompt, user_text):
    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.0,
        "ttl": 300,
    }
    start_time = time.perf_counter()
    response = requests.post(CHAT_URL, json=payload, timeout=300)
    response.raise_for_status()
    elapsed_seconds = round(time.perf_counter() - start_time, 2)

    raw_reply = response.json()["choices"][0]["message"]["content"].strip()
    return raw_reply, elapsed_seconds


def clean_and_parse_json(raw_text):
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = [line for line in lines if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


def read_document_file(filepath):
    if filepath.lower().endswith(".pdf"):
        reader = PdfReader(filepath)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


# ==========================================
# 4. STEP A: BENCHMARK THE MODELS
# ==========================================
MODELS_TO_TEST = get_downloaded_qwen_models()

SYSTEM_PROMPT = (
    "You are a financial document data-extraction engine. "
    "Extract the following fields from the document text and return ONLY valid JSON "
    "(no markdown, no extra commentary): "
    + ", ".join(REQUIRED_FIELDS)
    + ". For total_amount_usd, return a plain number without a dollar sign. "
    "For tax_deductible, return true or false."
)

SAMPLE_BENCHMARK_TEXT = (
    "Invoice #INV-10042. Vendor: Summit Office Solutions. Date: 2026-10-15. "
    "Purchase of ergonomic desk chairs and monitors. Total: $3,150.00. Tax Deductible: Yes."
)

print("\n=== STARTING LOCAL LLM BENCHMARK ===")
benchmark_results = []

for model_id in MODELS_TO_TEST:
    print(f"\nTesting model: {model_id}")
    try:
        print("  -> Loading model into RAM (warm-up)...")
        ask_local_model(model_id, "Reply with the word OK.", "Ping")

        print("  -> Running timed JSON extraction test...")
        reply, duration = ask_local_model(model_id, SYSTEM_PROMPT, SAMPLE_BENCHMARK_TEXT)

        parsed = clean_and_parse_json(reply)
        has_all_fields = all(field in parsed for field in REQUIRED_FIELDS)
        amount_is_number = isinstance(parsed.get("total_amount_usd"), (int, float))

        passed = has_all_fields and amount_is_number
        status = "PASS (100% Schema Match)" if passed else "FAIL (Missing/Bad Fields)"
        print(f"  -> Result: {status} | Speed: {duration}s")

        benchmark_results.append({
            "model_id": model_id,
            "passed": passed,
            "speed_seconds": duration,
            "status": status,
        })

    except Exception as err:
        print(f"  -> ERROR testing {model_id}: {err}")
        benchmark_results.append({
            "model_id": model_id,
            "passed": False,
            "speed_seconds": 9999.0,
            "status": f"ERROR: {err}",
        })

os.makedirs(OUTPUT_DIR, exist_ok=True)
benchmark_csv = os.path.join(OUTPUT_DIR, "model_benchmark_scorecard.csv")
with open(benchmark_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["model_id", "passed", "speed_seconds", "status"])
    writer.writeheader()
    writer.writerows(benchmark_results)

# ==========================================
# 5. STEP B: SELECT THE WINNING MODEL
# ==========================================
passing_models = [m for m in benchmark_results if m["passed"]]
if not passing_models:
    raise RuntimeError("None of the models produced valid JSON. Check LM Studio logs.")

winner = sorted(passing_models, key=lambda x: x["speed_seconds"])[0]
winning_model_id = winner["model_id"]

print("\n==========================================")
print(f"WINNER SELECTED: {winning_model_id} ({winner['speed_seconds']}s)")
print("==========================================")

# ==========================================
# 6. STEP C: EXTRACT DOCUMENTS TO CSV
# ==========================================
os.makedirs(INPUT_DIR, exist_ok=True)
doc_files = [
    f for f in os.listdir(INPUT_DIR)
    if f.lower().endswith((".txt", ".pdf"))
]

if not doc_files:
    print(f"No .txt or .pdf files found in {INPUT_DIR}. Add files and re-run!")
    exit()

extracted_rows = []
print(f"\nProcessing {len(doc_files)} document(s) using {winning_model_id}...")

for filename in doc_files:
    filepath = os.path.join(INPUT_DIR, filename)
    raw_text = read_document_file(filepath)

    reply, duration = ask_local_model(winning_model_id, SYSTEM_PROMPT, raw_text)
    data = clean_and_parse_json(reply)
    data["source_file"] = filename
    data["model_used"] = winning_model_id
    data["extraction_seconds"] = duration
    extracted_rows.append(data)
    print(f"  -> Extracted {filename} in {duration}s")

summary_csv = os.path.join(OUTPUT_DIR, "extracted_financial_docs.csv")
csv_columns = ["source_file"] + REQUIRED_FIELDS + ["model_used", "extraction_seconds"]

with open(summary_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=csv_columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(extracted_rows)

print(f"\nDone! Reports saved to:\n  1. {benchmark_csv}\n  2. {summary_csv}")
