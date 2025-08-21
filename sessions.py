import os
import json
import uuid
from models.order import DEFAULT_STATE

SESSIONS_DIR = "sessions"
os.makedirs(SESSIONS_DIR, exist_ok=True)

def create_session() -> str:
    return str(uuid.uuid4())

def load_state(session_id: str) -> dict:
    path = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return DEFAULT_STATE.copy()

def save_state(session_id: str, new_state: dict) -> dict:
    old_state = load_state(session_id)
    merged = merge_state(old_state, new_state)
    path = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    with open(path, "w") as f:
        json.dump(merged, f, indent=2)
    return merged

def merge_state(old: dict, new: dict) -> dict:
    # Merge order deeply
    if "order" in new:
        for k, v in new["order"].items():
            if v:
                if isinstance(v, dict):
                    old["order"][k].update({key: val for key, val in v.items() if val})
                elif isinstance(v, list) and v:
                    if k == "items":
                        existing = {i["name"].lower(): i for i in old["order"].get("items", [])}
                        for item in v:
                            name = item["name"].lower()
                            if name in existing:
                                existing[name].update({key: val for key, val in item.items() if val})
                            else:
                                old["order"]["items"].append(item)
                    else:
                        old["order"][k] = v
                else:
                    old["order"][k] = v

    # Merge other keys
    for key, val in new.items():
        if key != "order" and val not in (None, [], {}):
            old[key] = val

    # Revalidate missing fields
    old["missing_fields"] = validate_order(old["order"])
    return old

def validate_order(order: dict) -> list:
    missing = []
    if not order["items"]:
        missing.append("items")
    else:
        for item in order["items"]:
            if not item.get("name") or not item.get("qty") or not item.get("size_or_weight"):
                missing.append("items")
                break
    if not order.get("delivery_date"):
        missing.append("delivery_date")
    if not order.get("payment_method"):
        missing.append("payment_method")
    if not order["contact"].get("name"):
        missing.append("contact.name")
    if not order["contact"].get("phone"):
        missing.append("contact.phone")
    if not order["contact"].get("address"):
        missing.append("contact.address")
    return missing
