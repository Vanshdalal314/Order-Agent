from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from models.order import ChatResponse
from agents.orchestration import run_graph, GRAPH
from sessions import create_session, load_state, save_state
import uvicorn

app = FastAPI()


# ---------------------------
# Request model
# ---------------------------
class Input(BaseModel):
    user_message: str


# ---------------------------
# Chat endpoint
# ---------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(req: Input, request: Request, response: Response):
    # Step 1: Get or create session_id
    session_id = request.cookies.get("session_id")
    if not session_id:
        session_id = create_session()

    # Step 2: Load existing session state
    state = load_state(session_id)

    # Step 3: Append current user message to transcript
    state["user_message"] = req.user_message
    state.setdefault("transcript", []).append(req.user_message)

    # Step 4: Run the state graph with updated state
    state = await GRAPH.ainvoke(state)

    # Step 5: Check if order is complete
    if state.get("status") == "needs_clarification" and not state.get("missing_fields"):
        state["status"] = "completed"
        state["assistant_message"] = (
            f"✅ Your order has been placed!\n\n"
            f"📦 Item(s): {state['order']['items']}\n"
            f"📅 Delivery: {state['order']['delivery_date']}\n"
            f"💳 Payment: {state['order']['payment_method']}\n"
            f"📞 Contact: {state['order']['contact']}\n\n"
            "Thank you for ordering! 🎉"
        )

        # Save completed order
        save_state(session_id, state)

        # Step 6: Create new session with fresh JSON object
        new_session_id = create_session()
        from sessions import _fresh_state
        fresh_state = _fresh_state()  # fresh empty state for new user
        save_state(new_session_id, fresh_state)

        # Update cookie to new session
        response.set_cookie(key="session_id", value=new_session_id)

        # Step 7: Return completed order + new session ID
        return ChatResponse(
            session_id=new_session_id,  # new session for next user
            assistant_message=state["assistant_message"],  # completed order info
            state=state  # show completed order
        )

    # Step 8: If order not completed, continue with existing session
    response.set_cookie(key="session_id", value=session_id)
    return ChatResponse(
        session_id=session_id,
        assistant_message=state.get("assistant_message", ""),
        state=state
    )


# ---------------------------
# Run FastAPI
# ---------------------------
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
