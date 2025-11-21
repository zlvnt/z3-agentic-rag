 ⚠️ The Problem:

  Agentic-RAG creates a brand new retriever instance for EVERY single query!

  RAG Observatory creates ONE retriever and reuses it for all queries.

  ---
  💥 Why This Causes Different Results:

  Creating a fresh retriever for each query might cause:
  1. Memory/cache differences - Fresh retriever has no warm cache
  2. Initialization randomness - FAISS might have some non-deterministic behavior
  3. Resource cleanup - Previous retriever gets garbage collected

  ---
  Ini masalahnya! Agentic-RAG seharusnya:
  1. Create retriever ONCE (di __init__ atau sebelum loop)
  2. Reuse untuk semua queries