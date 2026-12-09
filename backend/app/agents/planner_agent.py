import json
import logging

from app.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)

ALLOWED_AGENTS = (
    "market",
    "technical",
    "news",
    "analysis",
    "risk",
    "reflection",
    "report",
)
ALLOWED_AGENT_SET = frozenset(ALLOWED_AGENTS)

PLANNER_RESPONSE_SCHEMA = {
    "name": "planner_response",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "agents": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": list(ALLOWED_AGENTS),
                },
            }
        },
        "required": ["agents"],
        "additionalProperties": False,
    },
}

FALLBACK_PLAN = {"agents": ["report"]}


class PlannerAgent:

    def create_plan(self, user_query: str) -> dict[str, list[str]]:
        response = llm_service.chat(
            user_query,
            PLANNER_SYSTEM_PROMPT,
            json_schema=PLANNER_RESPONSE_SCHEMA,
        )

        try:
            parsed = json.loads(response)
        except (json.JSONDecodeError, TypeError):
            logger.warning("PlannerAgent failed to parse LLM JSON response: %r", response)
            return {"agents": list(FALLBACK_PLAN["agents"])}

        if not isinstance(parsed, dict):
            logger.warning("PlannerAgent received non-object JSON response: %r", parsed)
            return {"agents": list(FALLBACK_PLAN["agents"])}

        agents = parsed.get("agents")
        if (
            not isinstance(agents, list)
            or not agents
            or not all(isinstance(agent, str) and agent in ALLOWED_AGENT_SET for agent in agents)
        ):
            logger.warning("PlannerAgent received invalid agents list: %r", agents)
            return {"agents": list(FALLBACK_PLAN["agents"])}

        return {"agents": list(agents)}


planner_agent = PlannerAgent()
