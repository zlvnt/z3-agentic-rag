"""
Interactive Gemini Chat - Model Tester

Simple CLI untuk test Gemini models availability.
Test both gemini-2.0-flash and gemini-2.0-flash-exp
"""

import os
from google import genai
from google.genai import types
from dotenv import load_dotenv


def test_model(api_key: str, model_name: str):
    """Test if model is available and working."""
    try:
        client = genai.Client(api_key=api_key)

        print(f"\n🧪 Testing model: {model_name}")
        print("-" * 50)

        # Simple test query
        response = client.models.generate_content(
            model=model_name,
            contents="Say 'Hello' in one word only"
        )

        print(f"✅ Model WORKS: {model_name}")
        print(f"Response: {response.text}")
        return True

    except Exception as e:
        print(f"❌ Model FAILED: {model_name}")
        print(f"Error: {e}")
        return False


def chat_interactive(api_key: str, model_name: str):
    """Interactive chat with Gemini."""
    client = genai.Client(api_key=api_key)

    config = types.GenerateContentConfig(
        temperature=0.7,
    )

    print(f"\n💬 Interactive Chat - Model: {model_name}")
    print("=" * 50)
    print("Commands:")
    print("  - Type your message to chat")
    print("  - Type 'quit' or 'exit' to stop")
    print("  - Type 'switch' to change model")
    print("=" * 50)

    while True:
        try:
            # Get user input
            user_input = input("\n👤 You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Bye!")
                break

            if user_input.lower() == 'switch':
                return 'switch'

            # Call Gemini
            response = client.models.generate_content(
                model=model_name,
                contents=user_input,
                config=config
            )

            print(f"\n🤖 Gemini: {response.text}")

        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Bye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            continue


def main():
    """Main function."""
    # Load API key from .env
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("❌ GEMINI_API_KEY not found in .env")
        print("Please set GEMINI_API_KEY in .env file")
        return

    print("🚀 Gemini Model Tester & Chat")
    print("=" * 50)

    # Models to test
    models = [
        "gemini-2.0-flash-exp",
        "gemini-2.0-flash",
        "gemini-2.5-flash",
    ]

    print("\n📋 Testing models availability...")
    working_models = []

    for model in models:
        if test_model(api_key, model):
            working_models.append(model)

    if not working_models:
        print("\n❌ No models available!")
        return

    print(f"\n✅ Working models: {len(working_models)}")
    print("-" * 50)
    for i, model in enumerate(working_models, 1):
        print(f"{i}. {model}")

    # Select model
    current_model_idx = 0

    while True:
        current_model = working_models[current_model_idx]

        result = chat_interactive(api_key, current_model)

        if result == 'switch':
            print("\n🔄 Switching model...")
            print("Available models:")
            for i, model in enumerate(working_models, 1):
                marker = "👉" if i-1 == current_model_idx else "  "
                print(f"{marker} {i}. {model}")

            try:
                choice = input("\nSelect model number (or Enter to cancel): ").strip()
                if choice:
                    idx = int(choice) - 1
                    if 0 <= idx < len(working_models):
                        current_model_idx = idx
                        print(f"✅ Switched to: {working_models[current_model_idx]}")
                    else:
                        print("❌ Invalid choice")
            except ValueError:
                print("❌ Invalid input")
        else:
            break


if __name__ == "__main__":
    main()
