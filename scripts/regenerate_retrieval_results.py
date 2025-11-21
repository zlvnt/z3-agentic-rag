#!/usr/bin/env python3
"""Regenerate retrieval_text_results.json/csv from detailed JSON files."""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any

def load_results_from_detailed(detailed_dir: Path) -> List[Dict[str, Any]]:
    """Load all detailed JSON results."""
    results = []
    for json_file in sorted(detailed_dir.glob('*.json')):
        with open(json_file, 'r', encoding='utf-8') as f:
            results.append(json.load(f))
    return results

def extract_retrieval_text(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Extract retrieval text data from results."""
    output_data = []

    for result in results:
        test_id = result['test_id']

        # Extract retrieved chunks with full text
        # Use the actual number of chunks retrieved (includes adaptive fallback)
        retrieved_chunks = []
        docs_retrieved = result['retrieval_trace'].get('docs_retrieved', [])
        num_chunks = result['retrieval_trace'].get('num_chunks_retrieved', 0)

        # Get the full context text (concatenated from all retrieved chunks)
        full_context = result['retrieval_trace'].get('retrieved_context_preview', '')

        # For qualitative analysis, use the top N chunks that were actually retrieved
        # This includes adaptive fallback (top chunk even if it didn't pass threshold)
        actual_retrieved = docs_retrieved[:num_chunks] if num_chunks > 0 else []

        for doc in actual_retrieved:
            doc_source = doc.get('source', '')
            doc_name = doc_source.split('/')[-1] if '/' in doc_source else doc_source
            retrieved_chunks.append({
                'doc_name': doc_name,
                'text': full_context  # Full concatenated text for all chunks
            })

        entry = {
            'query_id': test_id,
            'original_query': result.get('query', ''),
            'reformulated_query': result.get('query', ''),
            'needs_reformulation': False,  # Will be filled from dataset
            'category': result['category'],
            'difficulty': result['difficulty'],
            'retrieved_chunks': retrieved_chunks,
            'num_chunks': result['retrieval_trace'].get('num_chunks_retrieved', 0)
        }
        output_data.append(entry)

    return output_data

def save_json(data: List[Dict[str, Any]], output_path: Path):
    """Save data as JSON."""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"✓ JSON saved: {output_path}")

def save_csv(data: List[Dict[str, Any]], output_path: Path):
    """Save data as CSV."""
    csv_data = []
    for entry in data:
        # Format retrieved chunks
        chunks_text = []
        for chunk in entry['retrieved_chunks']:
            doc_name = chunk['doc_name']
            text = chunk['text']
            # Remove [Docs] prefix if present at start
            text = text.replace('[Docs] ', '', 1) if text.startswith('[Docs] ') else text
            chunks_text.append(f"[{doc_name}]\n{text}")

        # Join chunks with separator
        retrieved_text_full = "\n\n---CHUNK SEPARATOR---\n\n".join(chunks_text)

        row = {
            'query_id': entry['query_id'],
            'original_query': entry['original_query'],
            'reformulated_query': entry['reformulated_query'],
            'needs_reformulation': 'Yes' if entry['needs_reformulation'] else 'No',
            'category': entry['category'],
            'difficulty': entry['difficulty'],
            'num_chunks': entry['num_chunks'],
            'retrieved_text_full': retrieved_text_full
        }
        csv_data.append(row)

    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['query_id', 'original_query', 'reformulated_query',
                      'needs_reformulation', 'category', 'difficulty',
                      'num_chunks', 'retrieved_text_full']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_data)

    print(f"✓ CSV saved: {output_path}")

def add_dataset_metadata(data: List[Dict[str, Any]], dataset_path: Path):
    """Add original_query, reformulated_query, needs_reformulation from dataset."""
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)

    # Create mapping
    test_case_map = {tc['id']: tc for tc in dataset['test_cases']}

    for entry in data:
        test_id = entry['query_id']
        test_case = test_case_map.get(test_id, {})

        entry['original_query'] = test_case.get('original_query', entry['original_query'])
        entry['reformulated_query'] = test_case.get('reformulated_query', entry['reformulated_query'])
        entry['needs_reformulation'] = test_case.get('needs_reformulation', False)

if __name__ == '__main__':
    # Paths
    detailed_dir = Path('results/threshold_mixed/detailed')
    dataset_path = Path('datasets/z3_agent_tests_threshold_mixed.json')
    json_output = Path('results/threshold_mixed/retrieval_text_results.json')
    csv_output = Path('results/threshold_mixed/retrieval_text_results.csv')

    print("Loading detailed results...")
    results = load_results_from_detailed(detailed_dir)
    print(f"✓ Loaded {len(results)} results")

    print("\nExtracting retrieval text data...")
    data = extract_retrieval_text(results)

    print("Adding dataset metadata...")
    add_dataset_metadata(data, dataset_path)

    print("\nSaving outputs...")
    save_json(data, json_output)
    save_csv(data, csv_output)

    print(f"\n✅ Done! Regenerated {len(data)} queries")
