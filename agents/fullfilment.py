from typing import Dict
class FulfillmentAgent:
    name = "fulfillment"

    async def run(self, state: Dict) -> Dict:
        state["assistant_message"] = "✅ Order placed! You’ll get delivery updates soon."
        state["status"] = "fulfilled"
        return state
