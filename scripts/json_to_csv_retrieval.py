#!/usr/bin/env python3
"""Convert retrieval_text_results.json to CSV format matching exp_a1 format."""

import json
import csv
import sys
from pathlib import Path

def convert_json_to_csv(json_path: str, csv_path: str):
    """Convert JSON retrieval results to CSV format."""

    # Read JSON
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Prepare CSV data
    csv_data = []
    for entry in data:
        # Format retrieved chunks
        chunks_text = []
        for chunk in entry['retrieved_chunks']:
            doc_name = chunk['doc_name']
            text = chunk['text']
            # Remove [Docs] prefix if present
            text = text.replace('[Docs] ', '')
            chunks_text.append(f"[{doc_name}]\n{text}")

        # Join chunks with separator
        retrieved_text_full = "\n\n---CHUNK SEPARATOR---\n\n".join(chunks_text)

        # Create CSV row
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

    # Write CSV
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['query_id', 'original_query', 'reformulated_query',
                      'needs_reformulation', 'category', 'difficulty',
                      'num_chunks', 'retrieved_text_full']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_data)

    print(f"✓ Converted {len(csv_data)} queries")
    print(f"✓ CSV saved to: {csv_path}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python json_to_csv_retrieval.py <json_path> <csv_path>")
        sys.exit(1)

    json_path = sys.argv[1]
    csv_path = sys.argv[2]

    convert_json_to_csv(json_path, csv_path)
