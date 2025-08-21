import json
import os
import google.generativeai as genai
from models.order import Order, OrderItem, Contact
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash"

genai.configure(api_key=GEMINI_API_KEY)


class GeminiClient:
    def __init__(self, model=MODEL):
        self.model = genai.GenerativeModel(model)

    def clean_json(self, raw: str) -> str:
        """Extract first valid JSON object from Gemini output."""
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            json_str = raw[start:end + 1]
            try:
                parsed = json.loads(json_str)
                return json.dumps(parsed)
            except json.JSONDecodeError as e:
                print("JSON parse error:", e)
                return "{}"
        return "{}"

    async def extract_order(self, state: dict) -> Order:
        """
        Extract order details using LLM, taking into account the full session state.
        """
        transcript = "\n".join(state.get("transcript", []))
        last_message = state.get("user_message", "")

        prompt = f"""
        Extract order details as JSON with fields:
        - items: list of {{name, qty, size_or_weight}}
        - delivery_date
        - payment_method
        - contact: {{name, phone, address}}

        Previous conversation:
        {transcript}

        Latest user message:
        {last_message}

        Keep previously extracted values if user does not provide them.
        Output JSON only.
        """

        resp = await self.model.generate_content_async(prompt)
        text = resp.candidates[0].content.parts[0].text
        print("RAW Gemini output:\n", text)

        text = self.clean_json(text)
        data = json.loads(text)

        # Fill missing fields with defaults
        for item in data.get("items", []):
            if "name" not in item or not item["name"]:
                item["name"] = ""
            if "qty" not in item or item["qty"] is None:
                item["qty"] = 0
            if "size_or_weight" not in item or not item["size_or_weight"]:
                item["size_or_weight"] = ""

        order = Order.model_validate(data)
                # Merge previous contact info
        order_data = order.model_dump()
        contact = order_data.get("contact") or {}
        prev_contact = state.get("order", {}).get("contact") or {}
        for k in ["name", "phone", "address"]:
            if not contact.get(k) and prev_contact.get(k):
                contact[k] = prev_contact[k]
        order_data["contact"] = contact


        # Ensure missing fields are always a list
        if order.items is None:
            order.items = []

        if not order.contact:
            order.contact = {"name": None, "phone": None, "address": None}

        return order

    async def clarify(self, state: dict) -> str:
        """
        Ask user for missing fields one by one based on current session state.
        """
        order_data = state.get("order", {})
        order = Order(**order_data)
        missing = state.get("missing_fields", [])

        # Determine the next missing field to ask for
        if not missing:
            return ""

        next_missing = missing[0]  # pick the first missing field
        transcript = "\n".join(state.get("transcript", []))

        # Prepare a prompt asking specifically for this field
        prompt = f"""
        We are processing a food order.

        Conversation so far:
        {transcript}

        Current extracted order:
        {order.model_dump_json(indent=2)}

        The next missing field is: {next_missing}.

        Write a polite, short question to the user asking ONLY for this missing detail.
        Example: "Could you please tell me your delivery date?"
        """

        resp = await self.model.generate_content_async(prompt)
        question = resp.candidates[0].content.parts[0].text.strip()

        # Update state so we remember what we asked for
        state["last_asked_field"] = next_missing
        state["assistant_message"] = question
        state["status"] = "needs_clarification"

        return question

