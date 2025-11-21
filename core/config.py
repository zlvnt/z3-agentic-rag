"""
Configuration management untuk Agentic RAG
"""
import os
import yaml
from typing import Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load .env file
load_dotenv()


@dataclass
class AgenticRAGConfig:
    """Configuration untuk Agentic RAG agent"""

    # Experiment metadata
    experiment_name: str = "exp_a1"
    description: str = "Agentic RAG with query analysis and reformulation"
    version: str = "1.0"

    # Gemini API settings
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # Agent settings
    prompt_template_path: str = "prompts/agent_prompt.txt"
    temperature: float = 0.3

    # Base RAG settings (from Exp9a1)
    base_rag_domain: str = "z3_agent"  # Use Exp9a1 config
    base_rag_config_path: Optional[str] = None

    # Evaluation settings
    enable_retrieval: bool = True  # Set False untuk test agent saja tanpa retrieval

    # Dataset settings
    support_dataset_path: str = "../golden_datasets/z3_agent_tests.json"
    nonsupport_dataset_path: str = "datasets/greeting_dataset.json"

    # Output settings
    save_reasoning_csv: bool = True


def load_config(config_path: str) -> AgenticRAGConfig:
    """
    Load configuration from YAML file

    Args:
        config_path: Path to YAML config file

    Returns:
        AgenticRAGConfig object
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config_dict = yaml.safe_load(f)

    # Get API key from environment or config
    api_key = config_dict.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "Gemini API key not found. Set in config file or GEMINI_API_KEY env var"
        )

    return AgenticRAGConfig(
        experiment_name=config_dict.get("experiment_name", "exp_a1"),
        description=config_dict.get("description", "Agentic RAG experiment"),
        version=config_dict.get("version", "1.0"),
        gemini_api_key=api_key,
        gemini_model=config_dict.get("gemini_model", "gemini-2.0-flash"),
        prompt_template_path=config_dict.get(
            "prompt_template_path", "prompts/agent_prompt.txt"
        ),
        temperature=config_dict.get("temperature", 0.3),
        base_rag_domain=config_dict.get("base_rag_domain", "z3_agent"),
        base_rag_config_path=config_dict.get("base_rag_config_path"),
        enable_retrieval=config_dict.get("enable_retrieval", True),
        support_dataset_path=config_dict.get(
            "support_dataset_path", "datasets/z3_agent_tests.json"
        ),
        nonsupport_dataset_path=config_dict.get(
            "nonsupport_dataset_path", "datasets/greeting_dataset.json"
        ),
        save_reasoning_csv=config_dict.get("save_reasoning_csv", True),
    )


def load_config_dict(config_path: str) -> Dict[str, Any]:
    """
    Load config as raw dictionary (for flexibility)

    Args:
        config_path: Path to YAML config file

    Returns:
        Config dictionary
    """
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
