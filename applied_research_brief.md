# Zero-Trust Accounting Automation: Evaluating Local, Privacy-First LLMs for Document Extraction

**Author:** Brady Erickson — University of Florida, Warrington College of Business  
**Project Repository:** [Local LLM Document Extraction (`local-llm-doc-benchmark`)](https://github.com/BradyErickson/local-llm-doc-benchmark)  
**Date:** December 2026

---

## 1. Executive Summary

Accounting and tax practices face a sharp tension between workflow efficiency and client confidentiality: staff want faster document intake, yet pasting sensitive financial records into unapproved cloud AI tools exposes client data to unacceptable governance and security risk. To test whether zero-trust, offline automation is viable on everyday office hardware, this benchmark evaluated three locally hosted, quantized Qwen language models running strictly on a 32 GB RAM Windows laptop with integrated graphics—requiring no dedicated GPU and zero external API calls. All three models passed strict 6-field JSON schema validation at 100% accuracy, but latency varied by more than 13×. The compact `qwen2.5-coder-3b-instruct-abliterated` (`Q4_K_S`, 1.83 GB) emerged as the clear operational winner at **4.66 seconds per document (~12.9 docs/min)**, proving that small, right-sized local models can handle routine structured financial extraction safely on standard firm hardware.

---

## 2. The Industry Problem: The Governance Gap

Demand for AI-assisted financial workflows has outpaced formal firm controls, leaving a measurable gap between everyday usage and written oversight:

- **Shadow AI and data exposure:** **75%** of employees using unapproved "shadow AI" tools admitted to sharing potentially sensitive data (*Journal of Accountancy*, Nov 2025), while only **33%** say employer-provided AI tools meet their needs.
- **Unauthorized financial disclosures:** **66%** of office professionals have used unauthorized AI at work, with **31%** pasting in financial info or confidential company documents (PagerDuty, 2026).
- **Policy lag across accounting firms:** **71%** of accounting and tax firms now use or test AI, yet only **36%** have a written, firmwide AI policy (Wolters Kluwer 2026 *Future Ready Accountant* report).

For accounting teams operating under strict confidentiality obligations, relying on public cloud tools before policies mature creates immediate compliance exposure. Local, on-device inference eliminates external data egress by design: client PDFs, vendor invoices, and extracted tables never leave the workstation or local firm network.

---

## 3. Methodology

The evaluation was structured to mirror hardware and software constraints typical of a solo practitioner, student analyst, or small CPA firm rather than a cloud data center.

- **Host Hardware:** Windows laptop, 32 GB system RAM, integrated graphics / CPU inference (no dedicated GPU).
- **Inference Server:** LM Studio running a local OpenAI-compatible REST API at `http://localhost:1235/v1` (non-default port `1235`), configured with Just-In-Time (JIT) model loading and a 300-second auto-eviction TTL.
- **Benchmark Harness (`run_doc_benchmark.py`):** Python script built with `requests`, `pypdf`, `json`, and `csv`. Each test run executed a warm-up ping prior to timed inference, enforced deterministic decoding (`temperature=0.0`), and applied strict 6-field JSON schema validation before accepting an output.
- **Models and Recorded Quantizations Tested:**
  - `qwen2.5-coder-3b-instruct-abliterated` — 3B parameters, `Q4_K_S` (1.83 GB)
  - `qwen3-vl-8b-instruct-abliterated-v2.0` — 8B parameters, GGUF (5.96 GB; exact quantization string not recorded in available summary data)
  - `huihui-qwen3.8-27b-abliterated` — 27B parameters, `Q3_K_XL` (14.26 GB)

*Data Scope Note:* Actual recorded quantizations (`Q4_K_S`, 5.96 GB GGUF, and `Q3_K_XL`) are reported above rather than generic `Q4_K_M` labels. Granular telemetry—including tokens per second, KV cache memory usage, and total test-document count—was not captured in the available benchmark summary records and is intentionally omitted rather than estimated.

---

## 4. Key Findings

Every tested model cleared the strict 6-field JSON schema check, shifting the selection decision entirely to speed, memory footprint, and hardware fit.

| Model | Params / Quant (Size) | Valid JSON Rate | Field Accuracy | Avg. Time / Doc | Relative Speed | Hardware Fit (32 GB RAM, iGPU) |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`qwen2.5-coder-3b-instruct-abliterated` (Winner)** | 3B / `Q4_K_S` (1.83 GB) | 100% (PASS) | 6/6 fields (100% match) | 4.66s (~12.9 docs/min) | 1.00× baseline | Ideal (minimal RAM overhead) |
| `qwen3-vl-8b-instruct-abliterated-v2.0` | 8B / GGUF* (5.96 GB) | 100% (PASS) | 6/6 fields (100% match) | 7.42s | 1.59× slower (+2.76s) | Strong (comfortable headroom) |
| `huihui-qwen3.8-27b-abliterated` | 27B / `Q3_K_XL` (14.26 GB) | 100% (PASS) | 6/6 fields (100% match) | 62.23s | 13.35× slower (+57.57s) | Bottlenecked (RAM bandwidth) |

*\*Exact quantization label for the 8B GGUF file was not specified in the available summary records.*

**Observed Bottlenecks and Trade-Offs:**

- **RAM bandwidth saturation penalizes oversized models:** On a 32 GB shared-RAM laptop without a dedicated GPU, scaling from 3B to 27B produced zero accuracy improvement on structured 6-field extraction while driving latency up **13.35×** (4.66s to 62.23s per document). Once model weights occupy ~14.26 GB alongside the operating system, shared system-memory bandwidth becomes the primary throughput ceiling.
- **Diminishing returns in the mid-tier:** The 8B model (5.96 GB) remained responsive at 7.42s/doc (+2.76s over baseline) and offers an option for more complex or vision-language documents, but for plain text-based PDF extraction the 3B `Q4_K_S` model delivers materially higher throughput per gigabyte of RAM.
- **Uninstrumented runtime limits:** Tokens per second and KV cache utilization were not recorded in the available run summaries. Before scaling local batch jobs across longer multi-page filings or larger context windows, firms should monitor peak RAM allocation and prompt-length sensitivity directly inside LM Studio or the benchmark script.

---

## 5. Practical Recommendations

### Where Local Models Work Today for Small CPA Firms
Compact local LLMs (3B–8B class) are practical today as **pre-processing and intake assistants** for repetitive, well-defined extraction tasks—converting standard text-based PDFs such as vendor invoices, receipts, and routine expense summaries into structured CSV staging files. Running these jobs locally eliminates external API subscription fees, works offline, and removes the risk of sensitive client numbers traversing third-party cloud servers.

### Why Human-in-the-Loop CPA Review Remains Mandatory
A 100% schema pass rate under controlled test conditions does not remove professional judgment or audit risk. Local models can still misread scanned or low-contrast PDFs, overlook handwritten adjustments, or misclassify ambiguous items that depend on GAAP cutoff, materiality, or tax-basis rules. Extracted figures should always enter the accounting workflow as **draft inputs** tied back to source PDFs, never as final posted entries.

### A Simple 3-Step Adoption Rule

1. **Contain the Data First:** Establish a written firmwide AI policy restricting confidential client records from unapproved cloud tools, and pilot document automation exclusively inside local or firm-controlled environments.
2. **Right-Size the Model to the Task:** Default to compact, quantized models (3B–8B) for narrow, schema-validated tasks like JSON/CSV extraction rather than deploying oversized models that saturate workstation memory.
3. **Require Exception-Based Human Sign-Off:** Treat every extracted row as a draft workpaper—automate schema and total-reconciliation checks, then require reviewer sign-off against the original PDF prior to ledger posting or client filing.
