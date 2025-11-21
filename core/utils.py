"""
Utility functions untuk Agentic RAG
"""
import json
from typing import List, Dict, Any


def load_dataset(dataset_path: str) -> Dict[str, Any]:
    """
    Load test dataset dari JSON file

    Args:
        dataset_path: Path to JSON dataset file

    Returns:
        Dataset dictionary
    """
    with open(dataset_path, "r", encoding="utf-8") as f:
        return json.load(f)


def merge_datasets(support_dataset_path: str, nonsupport_dataset_path: str) -> List[Dict[str, Any]]:
    """
    Merge support queries dan non-support queries

    Args:
        support_dataset_path: Path to support queries (existing golden dataset)
        nonsupport_dataset_path: Path to non-support queries (greeting dataset)

    Returns:
        List of all test cases
    """
    support_data = load_dataset(support_dataset_path)
    nonsupport_data = load_dataset(nonsupport_dataset_path)

    # Extract test cases
    all_test_cases = []

    # Add support queries with agent metadata
    for test_case in support_data.get("test_cases", []):
        # Add agent_should_retrieve if not exists
        if "agent_should_retrieve" not in test_case:
            test_case["agent_should_retrieve"] = True
        all_test_cases.append(test_case)

    # Add non-support queries
    all_test_cases.extend(nonsupport_data.get("test_cases", []))

    return all_test_cases


def calculate_decision_accuracy(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate agent decision accuracy (need_retrieval decision)

    Args:
        results: List of evaluation results

    Returns:
        Dictionary dengan TP, TN, FP, FN, accuracy, precision, recall
    """
    tp = 0  # Correctly decided to retrieve
    tn = 0  # Correctly decided NOT to retrieve
    fp = 0  # Incorrectly decided to retrieve (should skip)
    fn = 0  # Incorrectly decided to skip (should retrieve)

    for result in results:
        expected = result.get("agent_should_retrieve", True)
        predicted = result.get("agent_decision", {}).get("need_retrieval", True)

        if expected and predicted:
            tp += 1
        elif not expected and not predicted:
            tn += 1
        elif not expected and predicted:
            fp += 1
        elif expected and not predicted:
            fn += 1

    total = len(results)
    accuracy = (tp + tn) / total if total > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

    return {
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "accuracy": round(accuracy, 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1, 3),
        "total_queries": total
    }


def save_results(results: List[Dict[str, Any]], output_path: str):
    """
    Save results to JSON file

    Args:
        results: Evaluation results
        output_path: Output file path
    """
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def print_summary(metrics: Dict[str, Any]):
    """
    Print summary metrics

    Args:
        metrics: Metrics dictionary
    """
    print("\n" + "=" * 60)
    print("AGENT DECISION ACCURACY")
    print("=" * 60)
    print(f"True Positives (Correct Retrieve):  {metrics['true_positives']}")
    print(f"True Negatives (Correct Skip):      {metrics['true_negatives']}")
    print(f"False Positives (Wrong Retrieve):   {metrics['false_positives']}")
    print(f"False Negatives (Wrong Skip):       {metrics['false_negatives']}")
    print("-" * 60)
    print(f"Accuracy:  {metrics['accuracy']:.3f}")
    print(f"Precision: {metrics['precision']:.3f}")
    print(f"Recall:    {metrics['recall']:.3f}")
    print(f"F1 Score:  {metrics['f1_score']:.3f}")
    print("=" * 60)
