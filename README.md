# Agentic RAG - Query Analysis & Reformulation

## Overview
Agentic RAG system yang menambahkan agent reasoning layer di atas base RAG system (Exp9a1).

**Agent capabilities:**
1. **Query Analysis** - Decide apakah query perlu retrieval atau tidak
2. **Query Reformulation** - Reformulate query untuk retrieval yang lebih optimal (conditional)

**Out of scope:**
- LLM answer generation (fokus ke agent reasoning + retrieval quality)
- Multi-step retrieval
- Multi-source routing

## Architecture

**Single Agent, One-Shot Approach:**
- 1 LLM call untuk analysis + reformulation sekaligus
- LLM: Gemini 2.0 Flash
- Output: Structured JSON
- Language: Bahasa Indonesia

## Project Structure

```
agentic-rag/
├── core/
│   ├── agent.py          # Main agentic RAG agent
│   ├── config.py         # Configuration management
│   └── utils.py          # Helper functions
├── prompts/
│   └── agent_prompt.txt  # Agent prompt template
├── configs/              # Experiment configs
├── datasets/
│   └── greeting_dataset.json  # Non-support queries (greeting, out-of-scope)
├── runners/
│   └── agentic_runner.py # Test runner
├── results/              # Experiment results
└── README.md
```

## Datasets

**Support queries (30):** From `../golden_datasets/ecommerce_30queries.json`
- Expected: `agent_should_retrieve = true`

**Non-support queries (~10-15):** From `datasets/greeting_dataset.json`
- Greetings, out-of-scope queries
- Expected: `agent_should_retrieve = false`

## Metrics

**Automated:**
- Retrieval Decision Accuracy (TP, TN, FP, FN)
- Retrieval Quality (Precision, Recall, F1, MRR) - untuk queries yang di-retrieve
- Latency, API cost

**Manual:**
- Reasoning quality assessment
- Reformulation quality assessment

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Key dependencies:**
- `google-genai` - Gemini API (new unified SDK)
- `langchain` - RAG framework
- `faiss-cpu` - Vector search
- `sentence-transformers` - Embeddings
- `pandas` - Data export
- `pyyaml` - Config management

### 2. Setup API Key

Create `.env` file:

```bash
cp .env.example .env
# Edit .env and add your Gemini API key
```

Or set environment variable:

```bash
export GEMINI_API_KEY="your_api_key_here"
```

Get API key from: https://aistudio.google.com/app/apikey

### 3. Project Structure (Standalone)

This project is **self-contained** with all dependencies copied:

```
agentic-rag/
├── z3_core/                    # RAG engine (from RAG Observatory)
├── data/vector_stores/         # FAISS indices
├── docs/                       # Knowledge base markdown docs
├── datasets/                   # Test datasets
├── configs/                    # RAG & Agent configs
├── core/                       # Agent implementation
├── runners/                    # Test runners
└── results/                    # Experiment results
```

**No external dependencies!** Everything needed is included.

## Usage

### Interactive Agent Testing

```bash
# Test agent interactively
python test_agent.py

# Results auto-saved to test_log.json
```

### Compare Reformulation Impact

```bash
# Test original vs reformulated queries
python test_reformulation_impact.py
```

### Full Experiment Run

```bash
# Run full experiment with 42 queries (30 support + 12 non-support)
python runners/agentic_runner.py

# Or specify custom config
python runners/agentic_runner.py --config configs/exp_a1.yaml --output results/exp_a1/

# Test agent only (no retrieval)
# Edit configs/exp_a1.yaml: set enable_retrieval: false
```

## Comparison Study

- **Baseline:** Non-agentic (Exp9a1 direct retrieval)
- **Exp-A1:** Agentic (analysis + reformulation)

---

## Origin

This project is a **standalone extension** of [RAG Observatory](https://github.com/your-username/rag-observatory).

**What's included from RAG Observatory:**
- `z3_core/` - RAG engine components (retrieval, vector search, reranking)
- `data/vector_stores/z3_agent_exp6/` - Pre-built FAISS index (MPNet embeddings, chunk=500)
- `docs/` - E-commerce knowledge base (returns, FAQ, contact, troubleshooting)
- `datasets/z3_agent_tests.json` - 30 golden test queries
- `configs/z3_agent.yaml` - Exp9a1 winning configuration (0.828 precision)

**What's new:**
- Agent-based query analysis & reformulation
- Interactive testing tools
- Agentic evaluation framework
- Comparison tools for reformulation impact

*Focus: Research-grade agentic RAG evaluation with full reproducibility*
