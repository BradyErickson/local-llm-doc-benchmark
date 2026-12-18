# Local LLM Document Extraction Benchmark (`Local_AI_Doc_Benchmark`)

**75%** of employees using unapproved "shadow AI" tools have admitted to sharing potentially sensitive data (*Journal of Accountancy*, Nov 2025), and while **71%** of accounting and tax firms use or test AI, only **36%** maintain a written firmwide AI policy (Wolters Kluwer 2026 *Future Ready Accountant* report). This repository benchmarks fully offline, locally hosted LLMs running on standard 32 GB RAM office hardware to test whether privacy-first financial document extraction works without dedicated GPUs, cloud APIs, or client-data exposure.

> For the executive write-up, governance analysis, and CPA firm adoption guide, see [`applied_research_brief.md`](./applied_research_brief.md).

## What It Does

`run_doc_benchmark.py` runs an automated, deterministic extraction benchmark against a local LM Studio server:

- Extracts text from financial PDFs using `pypdf`.
- Sends a warm-up ping to eliminate cold-start skew before timing model runs.
- Queries LM Studio's local OpenAI-compatible REST API at `http://localhost:1235/v1` with `temperature=0.0`.
- Enforces strict **6-field JSON schema validation** on every model response.
- Records extraction results and timing benchmarks to CSV (`extracted_financial_docs.csv` and `model_benchmark_scorecard.csv`).

## Tech Stack & Test Environment

- **Language & Libraries:** Python, `requests`, `pypdf`, `json`, `csv`
- **Local Inference Server:** LM Studio OpenAI-compatible REST API on `http://localhost:1235/v1` (non-default port `1235`), Just-In-Time (JIT) loading, 300s auto-eviction TTL
- **Hardware:** Windows laptop, 32 GB system RAM, integrated graphics / CPU inference (no dedicated GPU)

## Benchmark Results

| Model | Params / Quant (Size) | Result | Avg. Time / Doc | Relative Speed |
| :--- | :--- | :---: | :---: | :---: |
| **`qwen2.5-coder-3b-instruct-abliterated` (Winner)** | 3B / `Q4_K_S` (1.83 GB) | PASS (6/6 fields, 100%) | 4.66s (~12.9 docs/min) | 1.00× baseline |
| `qwen3-vl-8b-instruct-abliterated-v2.0` | 8B / GGUF* (5.96 GB) | PASS (6/6 fields, 100%) | 7.42s | 1.59× slower (+2.76s) |
| `huihui-qwen3.8-27b-abliterated` | 27B / `Q3_K_XL` (14.26 GB) | PASS (6/6 fields, 100%) | 62.23s | 13.35× slower (+57.57s) |

*\*Exact quantization string for the 8B GGUF model was not recorded in the available summary data. Tokens per second and KV cache utilization were not captured in the summary records.*

**Bottom Line:** All three models achieved 100% accuracy on the 6-field schema test, but the 27B `Q3_K_XL` model hit memory-bandwidth bottlenecks on 32 GB shared RAM—running **13.35× slower** than the 3B winner with zero accuracy gain.

## Quick Start: Run Locally with LM Studio

1. **Install dependencies:**
   ```bash
   pip install requests pypdf
   ```
2. **Download models in LM Studio:** Load any of the tested Qwen GGUF models listed in the table above (recommended baseline: `qwen2.5-coder-3b-instruct-abliterated`, `Q4_K_S`, 1.83 GB).
3. **Start the local API server on port `1235`:**
   - Open LM Studio → **Local Server** tab.
   - Set the server port to **`1235`** (`http://localhost:1235/v1`).
   - Enable **Just-In-Time (JIT) loading** and set the **Auto-Evict TTL** to **`300` seconds**.
   - Click **Start Server**.
4. **Run the benchmark script:**
   ```bash
   python run_doc_benchmark.py
   ```
5. **Inspect outputs:** Review the generated CSV logs (`model_benchmark_scorecard.csv` and `extracted_financial_docs.csv`) and compare against your source PDFs before using any extracted figures downstream.

## Repository Contents

- `applied_research_brief.md` — 1–2 page executive research brief formatted for PDF export and LinkedIn Featured.
- `run_doc_benchmark.py` — Local extraction and benchmarking harness.
- `model_benchmark_scorecard.csv` — Recorded benchmark timing and validation scorecard.
- `extracted_financial_docs.csv` — Structured document extraction output.
- `interactive_benchmark_scorecard_visual.html` — Interactive visual comparison of benchmark results.

## Responsible Use

All extracted outputs should be treated as **draft workpapers** subject to human-in-the-loop CPA review and reconciliation against source documents before posting or filing.
