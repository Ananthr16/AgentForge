"""TestGenerationAgent."""

from .base_agent import BaseAgent


class TestGenerationAgent(BaseAgent):
    agent_name = "TestGenerationAgent"
    default_stage = "test_generation"
    default_task = "Generate pytest tests for detected user routes."
    artifact_filename = "generated_tests.json"
