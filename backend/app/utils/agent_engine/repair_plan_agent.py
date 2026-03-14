"""RepairPlanAgent."""

from .base_agent import BaseAgent


class RepairPlanAgent(BaseAgent):
    agent_name = "RepairPlanAgent"
    default_stage = "repair"
    default_task = "Produce a repair plan for identified issues."
    artifact_filename = "repair_plan.json"
