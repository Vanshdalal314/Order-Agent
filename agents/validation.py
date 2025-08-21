from typing import Dict

class ValidationAgent:
    name = "validation"

    async def run(self, state: Dict) -> Dict:
        # Simple validation
        state["status"] = "validated"
        return state
