"""
Simple Agent Tester - Interactive CLI untuk test agent reasoning
"""
import os
import json
from datetime import datetime
from dotenv import load_dotenv

# Load .env file
load_dotenv()

from core.agent import AgenticRAG
from core.config import load_config


def save_to_log(query: str, result: dict, log_file: str):
    """Save query and result to JSON log file"""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "response": result
    }

    # Load existing log or create new
    if os.path.exists(log_file):
        with open(log_file, "r", encoding="utf-8") as f:
            try:
                log_data = json.load(f)
            except json.JSONDecodeError:
                log_data = []
    else:
        log_data = []

    # Append new entry
    log_data.append(log_entry)

    # Save back
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2, ensure_ascii=False)


def main():
    """Interactive agent testing"""

    # Load config
    config_path = os.path.join(os.path.dirname(__file__), "configs/exp_a1.yaml")
    print(f"📄 Loading config: {config_path}")

    try:
        config = load_config(config_path)
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        return

    # Initialize agent
    print(f"🤖 Initializing agent with model: {config.gemini_model}, temperature: {config.temperature}")
    try:
        agent = AgenticRAG(
            api_key=config.gemini_api_key,
            model_name=config.gemini_model,
            prompt_template_path=os.path.join(os.path.dirname(__file__), config.prompt_template_path),
            temperature=config.temperature
        )
        print("✅ Agent ready!\n")
    except Exception as e:
        print(f"❌ Error initializing agent: {e}")
        return

    # Setup log file
    log_file = os.path.join(os.path.dirname(__file__), "test_log.json")
    print(f"💾 Logging to: {log_file}\n")

    # Interactive loop
    print("=" * 60)
    print("AGENTIC RAG - SIMPLE TESTER")
    print("=" * 60)
    print("Masukkan query untuk test agent reasoning.")
    print("Ketik 'exit' atau 'quit' untuk keluar.\n")

    while True:
        # Get input
        try:
            query = input("Query: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Bye!")
            break

        # Check exit
        if query.lower() in ['exit', 'quit', 'q']:
            print("👋 Bye!")
            break

        if not query:
            continue

        # Process query
        print("\n🔄 Processing...")
        try:
            result = agent.analyze_and_reformulate(query)

            # Save to log
            save_to_log(query, result, log_file)
            print("💾 Saved to log")

            # Display results
            print("\n" + "─" * 60)
            print("📊 AGENT RESPONSE:")
            print("─" * 60)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print("─" * 60)

            # Summary
            print("\n📝 SUMMARY:")
            print(f"  Need Retrieval: {result['need_retrieval']}")
            print(f"  Query Type: {result['query_type']}")
            print(f"  Reasoning: {result['reasoning']}")

            if result['need_retrieval']:
                print(f"\n  Needs Reformulation: {result['needs_reformulation']}")
                if result['needs_reformulation']:
                    print(f"  Original: {query}")
                    print(f"  Reformulated: {result['reformulated_query']}")
                    print(f"  Why: {result['reformulation_reasoning']}")

            print("\n")

        except json.JSONDecodeError as e:
            print(f"\n❌ JSON Parse Error: {e}")
            print("LLM output tidak valid JSON. Coba lagi.\n")
            # Save error to log
            error_result = {"error": "JSON Parse Error", "details": str(e)}
            save_to_log(query, error_result, log_file)
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
            # Save error to log
            error_result = {"error": "Processing Error", "details": str(e)}
            save_to_log(query, error_result, log_file)


if __name__ == "__main__":
    main()
