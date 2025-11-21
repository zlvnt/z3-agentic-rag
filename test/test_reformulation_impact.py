"""
Test Reformulation Impact - Compare original vs reformulated query retrieval results
Using full RAG pipeline (Exp9a1: FAISS + BGE Reranker + Relevance Filtering)
"""
import os
import json

from pathlib import Path
from z3_core.domain_config import load_domain_config
from z3_core.rag import retrieve_context


def test_query_pair(original: str, reformulated: str, domain: str = "z3_agent"):
    """Test both original and reformulated query using FULL RAG pipeline"""

    print("\n" + "=" * 70)
    print(f"ORIGINAL: {original}")
    print(f"REFORMULATED: {reformulated}")
    print("=" * 70)

    # Load config
    config = load_domain_config(domain)

    # Test original query with FULL pipeline
    print("\n📄 Testing ORIGINAL query (with reranker + filtering)...")
    try:
        # Need to get actual docs, not just context string
        # Build retriever and apply full pipeline manually
        from z3_core.vector import get_retriever
        retriever = get_retriever(
            vector_dir=Path(config.vector_store_dir),
            embedding_model=config.embedding_model,
            k=config.retrieval_k
        )

        # Step 1: Retrieve initial docs
        docs_orig = retriever.get_relevant_documents(original)
        print(f"  Initial retrieval: {len(docs_orig)} docs")

        # Step 2: Apply reranker if enabled
        if config.use_reranker:
            from z3_core.reranker import BGEReranker
            reranker = BGEReranker(
                model_name=config.reranker_model,
                use_fp16=config.reranker_use_fp16
            )
            docs_orig = reranker.rerank(original, docs_orig, top_k=config.reranker_top_k)
            print(f"  After reranking: {len(docs_orig)} docs")

        # Step 3: Apply relevance filtering (same logic as pipeline)
        query_words = set(original.lower().split())
        docs_orig_filtered = []
        docs_orig_info = []

        for i, doc in enumerate(docs_orig):
            content_words = set(doc.page_content.lower().split())
            overlap = len(query_words.intersection(content_words))
            relevance_score = overlap / len(query_words) if query_words else 0

            passed = relevance_score >= config.relevance_threshold
            if passed:
                docs_orig_filtered.append(doc)

            docs_orig_info.append({
                "rank": i + 1,
                "source": doc.metadata.get("source", "unknown"),
                "relevance_score": relevance_score,
                "passed_threshold": passed,
                "text": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            })

        # Use filtered docs if any pass threshold, otherwise use all (same as pipeline)
        final_docs_orig = docs_orig_filtered if docs_orig_filtered else docs_orig
        print(f"  After filtering: {len(final_docs_orig)} docs (passed: {len(docs_orig_filtered)})")

        # Show retrieved text
        print("\n  📝 Retrieved Text:")
        for i, doc in enumerate(final_docs_orig, 1):
            print(f"\n  {'='*66}")
            print(f"  Chunk {i} - {os.path.basename(doc.metadata.get('source', 'unknown'))}")
            print(f"  {'='*66}")
            print(f"  {doc.page_content}")

        doc_names_orig = [os.path.basename(d.metadata.get("source", "")) for d in final_docs_orig]
        context_orig = "\n\n".join([d.page_content for d in final_docs_orig])

    except Exception as e:
        print(f"  ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        docs_orig_info = []
        doc_names_orig = []
        context_orig = ""
        final_docs_orig = []

    # Test reformulated query with FULL pipeline
    print("\n📄 Testing REFORMULATED query (with reranker + filtering)...")
    try:
        # Reuse retriever from above
        from z3_core.vector import get_retriever
        retriever = get_retriever(
            vector_dir=Path(config.vector_store_dir),
            embedding_model=config.embedding_model,
            k=config.retrieval_k
        )

        # Step 1: Retrieve initial docs
        docs_reform = retriever.get_relevant_documents(reformulated)
        print(f"  Initial retrieval: {len(docs_reform)} docs")

        # Step 2: Apply reranker if enabled
        if config.use_reranker:
            from z3_core.reranker import BGEReranker
            reranker = BGEReranker(
                model_name=config.reranker_model,
                use_fp16=config.reranker_use_fp16
            )
            docs_reform = reranker.rerank(reformulated, docs_reform, top_k=config.reranker_top_k)
            print(f"  After reranking: {len(docs_reform)} docs")

        # Step 3: Apply relevance filtering (same logic as pipeline)
        query_words = set(reformulated.lower().split())
        docs_reform_filtered = []
        docs_reform_info = []

        for i, doc in enumerate(docs_reform):
            content_words = set(doc.page_content.lower().split())
            overlap = len(query_words.intersection(content_words))
            relevance_score = overlap / len(query_words) if query_words else 0

            passed = relevance_score >= config.relevance_threshold
            if passed:
                docs_reform_filtered.append(doc)

            docs_reform_info.append({
                "rank": i + 1,
                "source": doc.metadata.get("source", "unknown"),
                "relevance_score": relevance_score,
                "passed_threshold": passed,
                "text": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            })

        # Use filtered docs if any pass threshold, otherwise use all (same as pipeline)
        final_docs_reform = docs_reform_filtered if docs_reform_filtered else docs_reform
        print(f"  After filtering: {len(final_docs_reform)} docs (passed: {len(docs_reform_filtered)})")

        # Show retrieved text
        print("\n  📝 Retrieved Text:")
        for i, doc in enumerate(final_docs_reform, 1):
            print(f"\n  {'='*66}")
            print(f"  Chunk {i} - {os.path.basename(doc.metadata.get('source', 'unknown'))}")
            print(f"  {'='*66}")
            print(f"  {doc.page_content}")

        doc_names_reform = [os.path.basename(d.metadata.get("source", "")) for d in final_docs_reform]
        context_reform = "\n\n".join([d.page_content for d in final_docs_reform])

    except Exception as e:
        print(f"  ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        docs_reform_info = []
        doc_names_reform = []
        context_reform = ""
        final_docs_reform = []

    # Compare results
    print("\n📊 COMPARISON:")

    # Compare by actual text content
    text_changed = context_orig != context_reform

    if not text_changed:
        print("  ✅ IDENTICAL - Reformulation retrieved EXACT SAME text")
    else:
        print("  🔄 TEXT CHANGED - Reformulation retrieved DIFFERENT text!")

        # Show chunk count comparison
        print(f"\n  Original: {len(final_docs_orig)} chunks")
        print(f"  Reformulated: {len(final_docs_reform)} chunks")

        # Try to identify what changed
        orig_texts = [d.page_content for d in final_docs_orig]
        reform_texts = [d.page_content for d in final_docs_reform]

        # Find new/removed chunks
        new_chunks = [t for t in reform_texts if t not in orig_texts]
        removed_chunks = [t for t in orig_texts if t not in reform_texts]

        if new_chunks:
            print(f"\n  ➕ NEW CHUNKS ({len(new_chunks)}):")
            for i, chunk in enumerate(new_chunks, 1):
                preview = chunk[:150].replace('\n', ' ')
                print(f"     {i}. {preview}...")

        if removed_chunks:
            print(f"\n  ➖ REMOVED CHUNKS ({len(removed_chunks)}):")
            for i, chunk in enumerate(removed_chunks, 1):
                preview = chunk[:150].replace('\n', ' ')
                print(f"     {i}. {preview}...")

        # Check if just reordering
        if set(orig_texts) == set(reform_texts):
            print("\n  ℹ️  NOTE: Same chunks but DIFFERENT ORDER (reranking effect)")

    # Return structured data
    return {
        "doc_names_orig": doc_names_orig,
        "doc_names_reform": doc_names_reform,
        "docs_orig_info": docs_orig_info,
        "docs_reform_info": docs_reform_info,
        "context_orig": context_orig,
        "context_reform": context_reform,
        "text_changed": text_changed
    }


def main():
    """Load test log and compare reformulated queries using full RAG pipeline"""

    log_file = os.path.join(os.path.dirname(__file__), "test_log.json")

    # Load test log
    print(f"📂 Loading test log: {log_file}")
    print(f"🔧 Using FULL RAG pipeline: FAISS + BGE Reranker + Relevance Filtering")
    with open(log_file, "r", encoding="utf-8") as f:
        log_data = json.load(f)

    # Filter queries that were reformulated
    reformulated_queries = [
        entry for entry in log_data
        if entry["response"].get("needs_reformulation") == True
    ]

    print(f"Found {len(reformulated_queries)} reformulated queries\n")

    # Test each pair
    results = []
    for i, entry in enumerate(reformulated_queries, 1):
        original = entry["query"]
        reformulated = entry["response"]["reformulated_query"]

        print(f"\n{'#' * 70}")
        print(f"TEST #{i}/{len(reformulated_queries)}")
        print(f"{'#' * 70}")

        result = test_query_pair(original, reformulated)

        results.append({
            "original_query": original,
            "reformulated_query": reformulated,
            "original_doc_names": result["doc_names_orig"],
            "reformulated_doc_names": result["doc_names_reform"],
            "original_docs_info": result["docs_orig_info"],
            "reformulated_docs_info": result["docs_reform_info"],
            "context_orig": result["context_orig"],
            "context_reform": result["context_reform"],
            "text_changed": result["text_changed"]
        })

        print("") 

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    changed_count = sum(1 for r in results if r["text_changed"])
    print(f"Total reformulated queries: {len(results)}")
    print(f"Text changed: {changed_count} ({changed_count/len(results)*100:.1f}%)")
    print(f"No text change: {len(results) - changed_count}")

    # Save to JSON
    output_file = os.path.join(os.path.dirname(__file__), "reformulation_comparison.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "pipeline": "FAISS + BGE Reranker + Relevance Filtering (Exp9a1)",
            "summary": {
                "total_queries": len(results),
                "text_changed_count": changed_count,
                "no_change_count": len(results) - changed_count,
                "change_percentage": round(changed_count/len(results)*100, 1) if len(results) > 0 else 0
            },
            "comparisons": results
        }, f, indent=2, ensure_ascii=False)

    print(f"\n💾 Results saved to: {output_file}")

    # Export to CSV for easier analysis
    try:
        import csv
        csv_file = os.path.join(os.path.dirname(__file__), "reformulation_comparison.csv")
        with open(csv_file, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Query ID",
                "Original Query",
                "Reformulated Query",
                "Text Changed",
                "Orig Chunks Count",
                "Reform Chunks Count",
                "Context Full (Original)",
                "Context Full (Reformulated)"
            ])

            for i, r in enumerate(results, 1):
                # Use full text, not preview
                orig_full = r["context_orig"] if r["context_orig"] else ""
                reform_full = r["context_reform"] if r["context_reform"] else ""

                writer.writerow([
                    f"Q{i}",
                    r["original_query"],
                    r["reformulated_query"],
                    "Yes" if r["text_changed"] else "No",
                    len(r["original_docs_info"]),
                    len(r["reformulated_docs_info"]),
                    orig_full,
                    reform_full
                ])

        print(f"📊 CSV export saved to: {csv_file}")
    except Exception as e:
        print(f"⚠️  CSV export failed: {e}")


if __name__ == "__main__":
    main()
