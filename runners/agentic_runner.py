"""
Agentic RAG Test Runner

Run agentic RAG evaluation dengan merged dataset (support + non-support queries)
"""
import os
import sys
import json
import argparse
import time
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd

# Add parent directory to path untuk import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.agent import AgenticRAG
from core.config import load_config
from core.utils import (
    merge_datasets,
    calculate_decision_accuracy,
    save_results,
    print_summary
)

# Import base RAG from z3_core
from z3_core.rag import retrieve_context
from z3_core.domain_config import load_domain_config


class AgenticRAGRunner:
    """Test runner untuk Agentic RAG evaluation"""

    def __init__(self, config_path: str):
        """
        Initialize runner

        Args:
            config_path: Path to config YAML file
        """
        self.config = load_config(config_path)
        self.results = []

        # Initialize agent
        print(f"Initializing agent with model: {self.config.gemini_model}")
        self.agent = AgenticRAG(
            api_key=self.config.gemini_api_key,
            model_name=self.config.gemini_model,
            prompt_template_path=os.path.join(
                os.path.dirname(__file__), "..", self.config.prompt_template_path
            ),
            temperature=self.config.temperature
        )

        # Load base RAG config (Exp9a1)
        print(f"Loading base RAG config: {self.config.base_rag_domain}")
        self.base_rag_config = load_domain_config(self.config.base_rag_domain)

    def load_test_cases(self) -> List[Dict[str, Any]]:
        """Load and merge test datasets"""
        support_path = os.path.join(
            os.path.dirname(__file__), "..", self.config.support_dataset_path
        )
        nonsupport_path = os.path.join(
            os.path.dirname(__file__), "..", self.config.nonsupport_dataset_path
        )

        print(f"Loading support dataset: {support_path}")
        print(f"Loading non-support dataset: {nonsupport_path}")

        test_cases = merge_datasets(support_path, nonsupport_path)
        print(f"Total test cases loaded: {len(test_cases)}")

        return test_cases

    def run_single_query(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run agentic RAG untuk single query

        Args:
            test_case: Test case dictionary

        Returns:
            Result dictionary
        """
        query = test_case["query"]
        query_id = test_case["id"]
        expected_should_retrieve = test_case.get("agent_should_retrieve", True)

        print(f"\nProcessing [{query_id}]: {query}")

        start_time = time.time()

        # Step 1 & 2: Agent analysis + reformulation
        agent_result = self.agent.analyze_and_reformulate(query)

        print(f"  → Agent decision: need_retrieval={agent_result['need_retrieval']}")
        print(f"  → Query type: {agent_result['query_type']}")
        print(f"  → Reasoning: {agent_result['reasoning']}")

        # Step 3: Retrieval (jika need_retrieval = true dan enabled)
        retrieval_result = None
        retrieved_docs = []
        retrieved_chunks_full = []  # Store full text chunks

        if agent_result["need_retrieval"] and self.config.enable_retrieval:
            query_for_retrieval = agent_result["reformulated_query"]

            if agent_result["needs_reformulation"]:
                print(f"  → Reformulated: {query_for_retrieval}")
                print(f"  → Reason: {agent_result['reformulation_reasoning']}")

            # Get full retrieval pipeline (same as test_reformulation_impact.py)
            from pathlib import Path
            from z3_core.vector import get_retriever

            retriever = get_retriever(
                vector_dir=Path(self.base_rag_config.vector_store_dir),
                embedding_model=self.base_rag_config.embedding_model,
                k=self.base_rag_config.retrieval_k
            )

            # Step 1: Retrieve initial docs
            docs = retriever.get_relevant_documents(query_for_retrieval)

            # Step 2: Apply reranker if enabled
            if self.base_rag_config.use_reranker:
                from z3_core.reranker import BGEReranker
                reranker = BGEReranker(
                    model_name=self.base_rag_config.reranker_model,
                    use_fp16=self.base_rag_config.reranker_use_fp16
                )
                docs = reranker.rerank(query_for_retrieval, docs, top_k=self.base_rag_config.reranker_top_k)

            # Step 3: Apply relevance filtering
            query_words = set(query_for_retrieval.lower().split())
            filtered_docs = []

            for doc in docs:
                content_words = set(doc.page_content.lower().split())
                overlap = len(query_words.intersection(content_words))
                relevance_score = overlap / len(query_words) if query_words else 0

                if relevance_score >= self.base_rag_config.relevance_threshold:
                    filtered_docs.append(doc)

            # Fallback: use all if none pass threshold
            final_docs = filtered_docs if filtered_docs else docs

            # Extract doc names and full text
            retrieved_docs = [os.path.basename(d.metadata.get("source", "")) for d in final_docs]
            retrieved_chunks_full = [
                {
                    "doc_name": os.path.basename(d.metadata.get("source", "")),
                    "text": d.page_content
                }
                for d in final_docs
            ]

            print(f"  → Retrieved {len(retrieved_docs)} docs: {retrieved_docs}")

        latency = time.time() - start_time

        # Compile result
        result = {
            "query_id": query_id,
            "query": query,
            "category": test_case.get("category", "unknown"),
            "difficulty": test_case.get("difficulty", "unknown"),
            "agent_should_retrieve": expected_should_retrieve,
            "expected_docs": test_case.get("expected_docs", []),

            # Agent decision
            "agent_decision": {
                "need_retrieval": agent_result["need_retrieval"],
                "query_type": agent_result["query_type"],
                "reasoning": agent_result["reasoning"]
            },

            # Agent reformulation
            "agent_reformulation": {
                "needs_reformulation": agent_result["needs_reformulation"],
                "original_query": query,
                "reformulated_query": agent_result["reformulated_query"],
                "reasoning": agent_result["reformulation_reasoning"]
            },

            # Retrieval
            "retrieval": {
                "enabled": self.config.enable_retrieval,
                "retrieved_docs": retrieved_docs,
                "num_docs": len(retrieved_docs),
                "retrieved_chunks_full": retrieved_chunks_full  # Full text chunks
            },

            # Metrics
            "latency_ms": round(latency * 1000, 2),

            # Decision accuracy
            "decision_correct": expected_should_retrieve == agent_result["need_retrieval"]
        }

        # Calculate retrieval metrics (jika applicable)
        if expected_should_retrieve and agent_result["need_retrieval"]:
            expected_set = set(test_case.get("expected_docs", []))
            retrieved_set = set(retrieved_docs)

            tp = len(expected_set & retrieved_set)
            fp = len(retrieved_set - expected_set)
            fn = len(expected_set - retrieved_set)

            precision = tp / len(retrieved_set) if len(retrieved_set) > 0 else 0
            recall = tp / len(expected_set) if len(expected_set) > 0 else 0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

            result["retrieval_metrics"] = {
                "precision": round(precision, 3),
                "recall": round(recall, 3),
                "f1_score": round(f1, 3),
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn
            }

        return result

    def run_all(self):
        """Run evaluation untuk semua test cases"""
        test_cases = self.load_test_cases()

        print("\n" + "=" * 60)
        print("STARTING AGENTIC RAG EVALUATION")
        print("=" * 60)

        for test_case in test_cases:
            try:
                result = self.run_single_query(test_case)
                self.results.append(result)
            except Exception as e:
                print(f"ERROR processing {test_case['id']}: {e}")
                # Add error result to maintain data integrity
                error_result = {
                    "query_id": test_case['id'],
                    "query": test_case['query'],
                    "category": test_case.get("category", "unknown"),
                    "difficulty": test_case.get("difficulty", "unknown"),
                    "agent_should_retrieve": test_case.get("agent_should_retrieve", True),
                    "expected_docs": test_case.get("expected_docs", []),
                    "error": str(e),
                    "agent_decision": {"need_retrieval": False, "query_type": "error", "reasoning": "Processing failed"},
                    "agent_reformulation": {"needs_reformulation": False, "original_query": test_case['query'], "reformulated_query": test_case['query'], "reasoning": "Error occurred"},
                    "retrieval": {"enabled": False, "retrieved_docs": [], "num_docs": 0},
                    "latency_ms": 0,
                    "decision_correct": False
                }
                self.results.append(error_result)
                # Continue dengan query lain

        print("\n" + "=" * 60)
        print("EVALUATION COMPLETED")
        print("=" * 60)

    def calculate_metrics(self) -> Dict[str, Any]:
        """Calculate aggregate metrics with enhanced breakdown"""
        # Agent decision accuracy
        decision_metrics = calculate_decision_accuracy(self.results)

        # Retrieval quality (hanya untuk queries yang di-retrieve)
        retrieval_results = [
            r for r in self.results
            if r["agent_should_retrieve"] and r["agent_decision"]["need_retrieval"]
        ]

        if retrieval_results:
            avg_precision = sum(
                r.get("retrieval_metrics", {}).get("precision", 0)
                for r in retrieval_results
            ) / len(retrieval_results)

            avg_recall = sum(
                r.get("retrieval_metrics", {}).get("recall", 0)
                for r in retrieval_results
            ) / len(retrieval_results)

            avg_f1 = sum(
                r.get("retrieval_metrics", {}).get("f1_score", 0)
                for r in retrieval_results
            ) / len(retrieval_results)

            # Breakdown by difficulty
            by_difficulty = {}
            for difficulty in ["easy", "medium", "hard"]:
                diff_results = [r for r in retrieval_results if r.get("difficulty") == difficulty]
                if diff_results:
                    by_difficulty[difficulty] = {
                        "count": len(diff_results),
                        "avg_precision": round(sum(r["retrieval_metrics"]["precision"] for r in diff_results) / len(diff_results), 3),
                        "avg_recall": round(sum(r["retrieval_metrics"]["recall"] for r in diff_results) / len(diff_results), 3),
                        "avg_f1": round(sum(r["retrieval_metrics"]["f1_score"] for r in diff_results) / len(diff_results), 3)
                    }

            # Reformulation counts (for reference only)
            reformulated = [r for r in retrieval_results if r["agent_reformulation"]["needs_reformulation"]]
            not_reformulated = [r for r in retrieval_results if not r["agent_reformulation"]["needs_reformulation"]]

            reformulation_impact = {
                "reformulated_count": len(reformulated),
                "not_reformulated_count": len(not_reformulated)
            }

            retrieval_metrics = {
                "avg_precision": round(avg_precision, 3),
                "avg_recall": round(avg_recall, 3),
                "avg_f1": round(avg_f1, 3),
                "num_queries_retrieved": len(retrieval_results),
                "by_difficulty": by_difficulty,
                "reformulation_impact": reformulation_impact
            }
        else:
            retrieval_metrics = None

        # Latency
        avg_latency = sum(r["latency_ms"] for r in self.results) / len(self.results)

        return {
            "experiment": self.config.experiment_name,
            "description": self.config.description,
            "decision_accuracy": decision_metrics,
            "retrieval_quality": retrieval_metrics,
            "performance": {
                "avg_latency_ms": round(avg_latency, 2),
                "total_queries": len(self.results)
            }
        }

    def save_outputs(self, output_dir: str):
        """Save results dan reports"""
        os.makedirs(output_dir, exist_ok=True)

        # Calculate metrics for report
        metrics = self.calculate_metrics()

        # 1. Detailed results (JSON)
        results_path = os.path.join(output_dir, "detailed_results.json")
        save_results(self.results, results_path)
        print(f"\n✅ Saved detailed results: {results_path}")

        # 2. Retrieval text results (JSON) - FULL text chunks
        self.save_retrieval_text_results_json(output_dir)

        # 3. Retrieval text results (CSV) - For spreadsheet analysis
        self.save_retrieval_text_results_csv(output_dir)

        # 4. Reasoning CSV (untuk manual evaluation LLM generation)
        if self.config.save_reasoning_csv:
            self.save_reasoning_csv(output_dir)

        # 5. Human-readable report (TXT)
        self.save_report_txt(output_dir, metrics)

        # 6. Print summary to console
        print_summary(metrics["decision_accuracy"])

        if metrics["retrieval_quality"]:
            print("\nRETRIEVAL QUALITY (untuk queries yang di-retrieve)")
            print("=" * 60)
            print(f"Avg Precision: {metrics['retrieval_quality']['avg_precision']:.3f}")
            print(f"Avg Recall:    {metrics['retrieval_quality']['avg_recall']:.3f}")
            print(f"Avg F1:        {metrics['retrieval_quality']['avg_f1']:.3f}")
            print(f"Queries:       {metrics['retrieval_quality']['num_queries_retrieved']}")

            # Show breakdown by difficulty
            if metrics['retrieval_quality'].get('by_difficulty'):
                print("\nBy Difficulty:")
                for diff, stats in metrics['retrieval_quality']['by_difficulty'].items():
                    print(f"  {diff.capitalize():8} (n={stats['count']:2}): P={stats['avg_precision']:.3f} R={stats['avg_recall']:.3f} F1={stats['avg_f1']:.3f}")

            # Show reformulation impact
            if metrics['retrieval_quality'].get('reformulation_impact'):
                impact = metrics['retrieval_quality']['reformulation_impact']
                print(f"\nReformulation Impact:")
                print(f"  Reformulated:     {impact['reformulated_count']} queries")
                if impact['reformulated_metrics']:
                    print(f"    P={impact['reformulated_metrics']['avg_precision']:.3f} R={impact['reformulated_metrics']['avg_recall']:.3f} F1={impact['reformulated_metrics']['avg_f1']:.3f}")
                print(f"  Not Reformulated: {impact['not_reformulated_count']} queries")
                if impact['not_reformulated_metrics']:
                    print(f"    P={impact['not_reformulated_metrics']['avg_precision']:.3f} R={impact['not_reformulated_metrics']['avg_recall']:.3f} F1={impact['not_reformulated_metrics']['avg_f1']:.3f}")

            print("=" * 60)

    def save_retrieval_text_results_json(self, output_dir: str):
        """Export retrieved text chunks (FULL) to JSON"""
        retrieval_data = []

        for r in self.results:
            # Only include queries yang di-retrieve
            if r["agent_decision"]["need_retrieval"] and r["retrieval"]["retrieved_chunks_full"]:
                retrieval_data.append({
                    "query_id": r["query_id"],
                    "original_query": r["query"],
                    "reformulated_query": r["agent_reformulation"]["reformulated_query"],
                    "needs_reformulation": r["agent_reformulation"]["needs_reformulation"],
                    "category": r["category"],
                    "difficulty": r["difficulty"],
                    "retrieved_chunks": r["retrieval"]["retrieved_chunks_full"],
                    "num_chunks": len(r["retrieval"]["retrieved_chunks_full"])
                })

        output_path = os.path.join(output_dir, "retrieval_text_results.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(retrieval_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved retrieval text results (JSON): {output_path}")

    def save_retrieval_text_results_csv(self, output_dir: str):
        """Export retrieved text chunks (FULL) to CSV for spreadsheet analysis"""
        rows = []

        for r in self.results:
            # Only include queries yang di-retrieve
            if r["agent_decision"]["need_retrieval"] and r["retrieval"]["retrieved_chunks_full"]:
                # Combine all chunks into one cell (separated by newlines)
                full_text = "\n\n---CHUNK SEPARATOR---\n\n".join(
                    [f"[{chunk['doc_name']}]\n{chunk['text']}" for chunk in r["retrieval"]["retrieved_chunks_full"]]
                )

                rows.append({
                    "query_id": r["query_id"],
                    "original_query": r["query"],
                    "reformulated_query": r["agent_reformulation"]["reformulated_query"],
                    "needs_reformulation": "Yes" if r["agent_reformulation"]["needs_reformulation"] else "No",
                    "category": r["category"],
                    "difficulty": r["difficulty"],
                    "num_chunks": len(r["retrieval"]["retrieved_chunks_full"]),
                    "retrieved_text_full": full_text
                })

        df = pd.DataFrame(rows)
        csv_path = os.path.join(output_dir, "retrieval_text_results.csv")
        df.to_csv(csv_path, index=False, encoding="utf-8")
        print(f"✅ Saved retrieval text results (CSV): {csv_path}")

    def save_report_txt(self, output_dir: str, metrics: Dict[str, Any]):
        """Generate human-readable report (similar to RAG Observatory)"""
        from datetime import datetime

        report_path = os.path.join(output_dir, f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")

        with open(report_path, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("AGENTIC RAG EVALUATION REPORT\n")
            f.write("=" * 60 + "\n\n")

            f.write(f"Experiment: {metrics['experiment']}\n")
            f.write(f"Description: {metrics['description']}\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Queries: {metrics['performance']['total_queries']}\n\n")

            f.write("-" * 60 + "\n")
            f.write("AGENT CONFIGURATION\n")
            f.write("-" * 60 + "\n")
            f.write(f"Model:        {self.config.gemini_model}\n")
            f.write(f"Temperature:  {self.config.temperature}\n")
            f.write(f"Base RAG:     {self.config.base_rag_domain}\n\n")

            # Decision accuracy
            decision = metrics["decision_accuracy"]
            f.write("-" * 60 + "\n")
            f.write("AGENT DECISION ACCURACY\n")
            f.write("-" * 60 + "\n")
            f.write(f"Accuracy:     {decision['accuracy']:.3f}\n")
            f.write(f"Precision:    {decision['precision']:.3f}\n")
            f.write(f"Recall:       {decision['recall']:.3f}\n")
            f.write(f"F1 Score:     {decision['f1_score']:.3f}\n\n")
            f.write(f"True Positives:  {decision['true_positives']} (correct retrieve)\n")
            f.write(f"True Negatives:  {decision['true_negatives']} (correct skip)\n")
            f.write(f"False Positives: {decision['false_positives']} (wrong retrieve)\n")
            f.write(f"False Negatives: {decision['false_negatives']} (wrong skip)\n\n")

            # Retrieval quality
            if metrics["retrieval_quality"]:
                retrieval = metrics["retrieval_quality"]
                f.write("-" * 60 + "\n")
                f.write("RETRIEVAL QUALITY (untuk queries yang di-retrieve)\n")
                f.write("-" * 60 + "\n")
                f.write(f"Avg Precision: {retrieval['avg_precision']:.3f}\n")
                f.write(f"Avg Recall:    {retrieval['avg_recall']:.3f}\n")
                f.write(f"Avg F1 Score:  {retrieval['avg_f1']:.3f}\n")
                f.write(f"Queries:       {retrieval['num_queries_retrieved']}\n\n")

                # By difficulty
                if retrieval.get('by_difficulty'):
                    f.write("-" * 60 + "\n")
                    f.write("BY DIFFICULTY\n")
                    f.write("-" * 60 + "\n")
                    for diff, stats in retrieval['by_difficulty'].items():
                        f.write(f"{diff.capitalize()} ({stats['count']} queries):\n")
                        f.write(f"  Precision: {stats['avg_precision']:.3f} | ")
                        f.write(f"Recall: {stats['avg_recall']:.3f} | ")
                        f.write(f"F1: {stats['avg_f1']:.3f}\n")
                    f.write("\n")

                # Reformulation counts
                if retrieval.get('reformulation_impact'):
                    impact = retrieval['reformulation_impact']
                    f.write("-" * 60 + "\n")
                    f.write("REFORMULATION COUNTS\n")
                    f.write("-" * 60 + "\n")
                    f.write(f"Reformulated: {impact['reformulated_count']}\n")
                    f.write(f"Not reformulated: {impact['not_reformulated_count']}\n")
                    f.write("\n")

            # Performance
            f.write("-" * 60 + "\n")
            f.write("PERFORMANCE\n")
            f.write("-" * 60 + "\n")
            f.write(f"Avg Latency: {metrics['performance']['avg_latency_ms']:.2f}ms\n\n")

            f.write("=" * 60 + "\n")

        print(f"✅ Saved human-readable report (TXT): {report_path}")

    def save_reasoning_csv(self, output_dir: str):
        """Export reasoning untuk manual evaluation"""
        rows = []

        for r in self.results:
            rows.append({
                "query_id": r["query_id"],
                "query": r["query"],
                "category": r["category"],
                "difficulty": r["difficulty"],
                "expected_should_retrieve": r["agent_should_retrieve"],
                "agent_need_retrieval": r["agent_decision"]["need_retrieval"],
                "agent_query_type": r["agent_decision"]["query_type"],
                "agent_reasoning": r["agent_decision"]["reasoning"],
                "decision_correct": r["decision_correct"],
                "needs_reformulation": r["agent_reformulation"]["needs_reformulation"],
                "reformulated_query": r["agent_reformulation"]["reformulated_query"],
                "reformulation_reasoning": r["agent_reformulation"]["reasoning"],
                "retrieved_docs": ", ".join(r["retrieval"]["retrieved_docs"]),
                "expected_docs": ", ".join(r["expected_docs"]),
                "error": r.get("error", "")  # Include error if exists
            })

        df = pd.DataFrame(rows)
        csv_path = os.path.join(output_dir, "agent_reasoning.csv")
        df.to_csv(csv_path, index=False, encoding="utf-8")
        print(f"✅ Saved reasoning CSV: {csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Run Agentic RAG evaluation")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/exp_a1.yaml",
        help="Path to config YAML file"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/exp_a1",
        help="Output directory for results"
    )

    args = parser.parse_args()

    # Resolve paths relative to agentic-rag directory
    script_dir = os.path.dirname(__file__)
    project_dir = os.path.join(script_dir, "..")

    config_path = os.path.join(project_dir, args.config)
    output_dir = os.path.join(project_dir, args.output)

    print(f"Config: {config_path}")
    print(f"Output: {output_dir}")

    # Run evaluation
    runner = AgenticRAGRunner(config_path)
    runner.run_all()
    runner.save_outputs(output_dir)

    print("\n✅ Agentic RAG evaluation completed!")


if __name__ == "__main__":
    main()
