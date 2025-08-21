from typing import Dict
class ConfirmationAgent:
    name = "confirmation"

    async def run(self, state: Dict) -> Dict:
        p = state.get("pricing", {})
        if not p:
            state["assistant_message"] = "Pricing not calculated yet."
            return state

        lines = "\n".join([f"- {l['name']} {l['size']} × {l['qty']} = {l['total']}" for l in p.get("lines", [])])
        msg = f"""Here’s your order summary:
{lines}
Subtotal: {p.get('subtotal',0)}, Taxes: {p.get('taxes',0)}, Delivery: {p.get('delivery',0)}
Grand Total: {p.get('grand_total',0)}
Reply CONFIRM to place the order or say what to change."""
        state["assistant_message"] = msg
        state["status"] = "awaiting_confirmation"
        return state
