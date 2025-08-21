from typing import Dict
from services.llm_client import GeminiClient
from models.order import Order

class ClarificationAgent:
    name = "missing_info"

    def __init__(self):
        self.gemini = GeminiClient()

    async def run(self, state: Dict) -> Dict:
        order_data = state.get("order", {})
        order = Order(**order_data)
        missing = state.get("missing_fields", [])

        if missing:
            ask = await self.gemini.clarify(state)
            state["assistant_message"] = ask
            state["status"] = "needs_clarification"
        else:
            state["status"] = "ready_for_validation"
            state["assistant_message"] = ""
        return state
