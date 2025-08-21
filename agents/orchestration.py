from typing import Dict, Any
from langgraph.graph import StateGraph, END
from agents.extraction import ExtractionAgent
from agents.clarification import ClarificationAgent
from agents.validation import ValidationAgent
from agents.pricing import PricingAgent
from agents.confirmation import ConfirmationAgent
from agents.fullfilment import FulfillmentAgent
from sessions import load_state, save_state

# Instantiate agents
extract = ExtractionAgent()
clarifier = ClarificationAgent()
validate = ValidationAgent()
price = PricingAgent()
confirm = ConfirmationAgent()
fulfill = FulfillmentAgent()


# ---- Transition functions ----
def _after_clarification(state: Dict[str, Any]):
    """
    After clarification:
    - If ready → validation
    - If still incomplete → END (wait for next user message)
    """
    if state.get("status") == "ready_for_validation":
        return "validation"
    return END


def _after_validation(state: Dict[str, Any]):
    """After validation, either move to pricing or stop."""
    return "pricing" if state.get("status") == "validated" else END


def _after_pricing(state: Dict[str, Any]):
    """After pricing, either move to confirmation or stop."""
    return "confirmation" if state.get("status") == "priced" else END


# ---- Build graph ----
def build_graph():
    g = StateGraph(dict)

    # Add agents as nodes
    g.add_node("extraction", extract.run)
    g.add_node("clarification", clarifier.run)
    g.add_node("validation", validate.run)
    g.add_node("pricing", price.run)
    g.add_node("confirmation", confirm.run)
    g.add_node("fulfillment", fulfill.run)

    # Entry point
    g.set_entry_point("extraction")

    # Define edges
    g.add_edge("extraction", "clarification")

    g.add_conditional_edges(
        "clarification", _after_clarification,
        {"validation": "validation", END: END}
    )

    g.add_conditional_edges(
        "validation", _after_validation,
        {"pricing": "pricing", END: END}
    )

    g.add_conditional_edges(
        "pricing", _after_pricing,
        {"confirmation": "confirmation", END: END}
    )

    g.add_edge("confirmation", "fulfillment")
    g.add_edge("fulfillment", END)

    return g.compile()


# Compiled graph
GRAPH = build_graph()


# ---- Runner with persistence ----
async def run_graph(session_id: str, user_input: str) -> dict:
    """
    Run the graph with the current session state.
    Save state back after each step.
    """
    # Load existing session state
    state = load_state(session_id)
    state["user_message"] = user_input

    # Run the state graph (async)
    new_state = await GRAPH.ainvoke(state)

    # Save updated state
    save_state(session_id, new_state)

    return new_state