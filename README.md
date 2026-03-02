# 📄 RFP Watch + Auto-Summary

> Drop a PDF → Get an executive summary. Automatically. Locally. Free.

Monitors a folder for new RFP PDFs and generates structured executive summaries using:
- **Zvec** — in-process vector database (no server needed)
- **sentence-transformers** — local embeddings (free, private, runs on your Mac)
- **Ollama + llama3** — local LLM (free, no API key, runs fully on your machine)

---

## 🚀 Quick Start

### Step 1 — Install Python 3.11 (required for Zvec)

Zvec requires **Python 3.10–3.12**. If you don't have it:

```bash
# Install Homebrew (if not already installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3.11
brew install python@3.11
```

### Step 2 — Run the install script

```bash
cd ~/Downloads/RFP_Watch_Demo
/opt/homebrew/bin/python3.11 install.sh
```

This creates a `.venv` virtual environment with all dependencies.

### Step 3 — Start Ollama (in a separate terminal)

```bash
# First time only — install Ollama
brew install ollama

# Start the Ollama server
ollama serve

# Pull the llama3 model (one-time download, ~4GB)
ollama pull llama3
```

### Step 4 — Start the Watcher

```bash
cd ~/Downloads/RFP_Watch_Demo
source .venv/bin/activate
python main.py
```

### Step 5 — Drop an RFP PDF

Copy any RFP PDF into `rfps/` — the watcher picks it up automatically.
Within 30–90 seconds (depending on model speed), a summary appears in `summaries/`.

---

## 📁 Folder Structure

```
RFP_Watch_Demo/
├── rfps/           ← DROP RFP PDFs HERE
├── summaries/      ← Auto-generated markdown summaries
├── zvec_store/     ← Zvec vector data (auto-managed)
├── rfp_registry.db ← SQLite deduplication tracker
│
├── main.py         ← Entry point
├── watcher.py      ← watchdog + threading
├── pipeline.py     ← Full parse→embed→query→summarize flow
├── parser.py       ← PDF text extraction + chunking
├── vector_store.py ← Zvec wrapper (embed + insert + query)
├── summarizer.py   ← 8 RAG questions + LLM summary generation
├── registry.py     ← SQLite deduplication (SHA256 hash)
├── notifier.py     ← macOS desktop + Slack notifications
│
├── config.yaml     ← All settings
├── .env.example    ← API key template
├── install.sh      ← Bootstrap installer
└── requirements.txt
```

---

## 🔧 Switching LLM Providers

Edit `config.yaml`:

```yaml
# ── Default: Ollama (free, local, no API key) ──────────────
llm_provider: ollama
ollama_model: llama3

# ── OpenAI (add OPENAI_API_KEY to .env) ─────────────────────
# llm_provider: openai
# openai_model: gpt-4o-mini

# ── Google Gemini (add GOOGLE_API_KEY to .env) ──────────────
# llm_provider: gemini
# gemini_model: gemini-1.5-flash
```

---

## 📋 What's in Each Summary?

Each `rfp_name_summary.md` includes:
- **Executive Overview** — 3-4 sentence briefing for quick go/no-go
- **Scope of Work**
- **Timeline & Deadlines**
- **Budget / Contract Value**
- **Eligibility Requirements**
- **Evaluation Criteria & Scoring Weights**
- **Contracting Agency & Point of Contact**
- **Compliance Requirements**
- **Period of Performance**

---

## ⚙️ How It Works (Architecture)

```
PDF dropped in rfps/
     ↓
watchdog detects new .pdf file
     ↓
registry.py → Already processed? (SHA256 check) → Skip if yes
     ↓
parser.py → Extract text → Split into 2000-char overlapping chunks
     ↓
vector_store.py → Embed with all-MiniLM-L6-v2 → Store in Zvec
     ↓
summarizer.py → 8 RAG queries against Zvec → Send context to Ollama
     ↓
markdown summary written to summaries/
     ↓
macOS desktop notification fired
```
