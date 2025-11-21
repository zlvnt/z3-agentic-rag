"""
Agentic RAG - Query Analysis & Reformulation Agent
"""
import json
import os
from typing import Dict, Any
from google import genai
from google.genai import types


class AgenticRAG:
    """
    Agent untuk analisis query dan reformulation

    Capabilities:
    - Analyze: Apakah query perlu retrieval?
    - Reformulate: Transform query untuk retrieval optimal
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-2.0-flash",
        prompt_template_path: str = "prompts/agent_prompt.txt",
        temperature: float = 0.3
    ):
        """
        Initialize agentic RAG agent

        Args:
            api_key: Gemini API key
            model_name: Gemini model name
            prompt_template_path: Path to prompt template file
            temperature: LLM temperature (0-1, lower = more consistent)
        """
        self.api_key = api_key
        self.model_name = model_name
        self.prompt_template_path = prompt_template_path
        self.temperature = temperature

        # Initialize Gemini client (new google-genai SDK)
        self.client = genai.Client(api_key=self.api_key)

        # Generation config
        self.generation_config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=self.temperature,
        )

        # Load prompt template
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self) -> str:
        """Load prompt template from file"""
        # Handle relative path from project root or absolute path
        if not os.path.isabs(self.prompt_template_path):
            # Try from agentic-rag directory
            base_path = os.path.join(os.path.dirname(__file__), "..")
            full_path = os.path.join(base_path, self.prompt_template_path)
        else:
            full_path = self.prompt_template_path

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Prompt template not found at: {full_path}\n"
                f"Current working directory: {os.getcwd()}"
            )

    def analyze_and_reformulate(self, query: str) -> Dict[str, Any]:
        """
        Analyze query dan reformulate jika perlu (one-shot)

        Args:
            query: User query

        Returns:
            Dictionary dengan:
            - need_retrieval: bool
            - query_type: str
            - reasoning: str
            - needs_reformulation: bool
            - reformulated_query: str
            - reformulation_reasoning: str
        """
        # Format prompt dengan query
        prompt = self.prompt_template.format(query=query)

        try:
            # Call LLM (one-shot) using new google-genai SDK
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=self.generation_config
            )

            # Parse JSON response
            result = json.loads(response.text)

            # Validate required fields
            required_fields = [
                "need_retrieval",
                "query_type",
                "reasoning",
                "needs_reformulation",
                "reformulated_query",
                "reformulation_reasoning"
            ]

            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")

            return result

        except json.JSONDecodeError as e:
            print(f"ERROR: Failed to parse JSON response: {e}")
            print(f"Response text: {response.text}")
            raise
        except Exception as e:
            print(f"ERROR: Agent analysis failed: {e}")
            raise

    def process(self, query: str, base_retriever=None) -> Dict[str, Any]:
        """
        Full agentic RAG process: analyze → reformulate → retrieve

        Args:
            query: User query
            base_retriever: RAG retriever object (optional, from z3_core)

        Returns:
            Complete result dengan agent reasoning + retrieval results
        """
        # Step 1 & 2: Analysis + Reformulation (one-shot)
        agent_result = self.analyze_and_reformulate(query)

        # Step 3: Retrieval (jika need_retrieval = true)
        retrieval_result = None
        if agent_result["need_retrieval"] and base_retriever is not None:
            query_for_retrieval = agent_result["reformulated_query"]

            # Call base retriever (Exp9a1)
            # Assuming base_retriever has get_context() or similar method
            retrieval_result = base_retriever.get_context(query_for_retrieval)

        # Combine results
        return {
            "query": query,
            "agent_analysis": {
                "need_retrieval": agent_result["need_retrieval"],
                "query_type": agent_result["query_type"],
                "reasoning": agent_result["reasoning"]
            },
            "agent_reformulation": {
                "needs_reformulation": agent_result["needs_reformulation"],
                "original_query": query,
                "reformulated_query": agent_result["reformulated_query"],
                "reasoning": agent_result["reformulation_reasoning"]
            },
            "retrieval": retrieval_result
        }


def create_agent(api_key: str, **kwargs) -> AgenticRAG:
    """Factory function untuk create agent instance"""
    return AgenticRAG(api_key=api_key, **kwargs)
