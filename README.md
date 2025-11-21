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