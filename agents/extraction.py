from typing import Dict
from services.llm_client import GeminiClient
from models.order import Order

class ExtractionAgent:
    name = "extraction"

    def __init__(self):
        self.gemini = GeminiClient()

    async def run(self, state: Dict) -> Dict:
        # Run LLM extraction using full session
        order = await self.gemini.extract_order(state)

        # Merge extracted order into state
        existing_order = state.get("order", {})
        if existing_order:
            # Merge items individually
            existing_items = {i["name"].lower(): i for i in existing_order.get("items", [])}
            for item in order.items:
                name = item.name.lower()
                if name in existing_items:
                    existing_items[name].update(item.model_dump())
                else:
                    existing_order["items"].append(item.model_dump())
            # Merge other order fields
            for key in ["delivery_date", "payment_method"]:
                value = getattr(order, key, None)
                if value:
                    existing_order[key] = value
            
            # ✅ Merge contact info
            existing_contact = existing_order.get("contact") or {}
            new_contact = order.contact.model_dump() if order.contact else {}
            for k in ["name", "phone", "address"]:
                if new_contact.get(k):
                    existing_contact[k] = new_contact[k]
            existing_order["contact"] = existing_contact
            
            state["order"] = existing_order
        else:
            state["order"] = order.model_dump()

        # Re-validate missing fields
        from sessions import validate_order
        state["missing_fields"] = validate_order(state["order"])
        state["status"] = "needs_clarification" if state["missing_fields"] else "ready_for_validation"

        return state
