import json
import re
from .config import OPENAI_API_KEY, OPENAI_MODEL

SYSTEM_PROMPT = """You are a careful property drone security analyst.
Analyze only what is stated or visible in the supplied frame. Do not invent identities,
license plates, intent, or facts. Return concise JSON with keys:
objects (array of strings), event_type (one of Observation, Person, Vehicle,
Delivery, Perimeter, Unknown), severity (Low, Medium, High), summary (string),
recommended_action (string). Treat behavior as suspicious only when evidence supports it.
"""

def _heuristic_analysis(description, timestamp, location, simulated_objects=None):
    text = description.lower()
    objects = list(simulated_objects or [])
    if not objects:
        for word in ["person", "truck", "car", "vehicle", "van", "suv", "package"]:
            if word in text and word not in objects:
                objects.append(word)
    event_type = "Observation"
    severity = "Low"
    summary = description
    action = "Continue routine monitoring."
    hour = int(timestamp[11:13]) if len(timestamp) >= 13 else 12

    if any(w in text for w in ["truck", "vehicle", "car", "van", "suv"]):
        event_type = "Vehicle"
        action = "Record vehicle movement and compare with later observations."
    if "package" in text or "unload" in text or "delivery" in text:
        event_type = "Delivery"
        action = "Log the delivery activity for property records."
    if "perimeter" in text or "fence" in text:
        event_type = "Perimeter"
        action = "Review perimeter movement against the property's access policy."
    if ("person" in text or "individual" in text) and event_type == "Observation":
        event_type = "Person"
        action = "Continue monitoring and retain the frame for review."
    if "person" in text or "individual" in text:
        if hour < 5 and any(w in text for w in ["standing", "loiter", "remain", "same area"]):
            severity = "High"
            action = "Review the person-at-night event and verify whether the area is authorized."
    return {
        "objects": sorted(set(objects)),
        "event_type": event_type,
        "severity": severity,
        "summary": summary,
        "recommended_action": action,
        "analysis_mode": "Heuristic fallback"
    }

def _extract_json(text):
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("Model response did not contain JSON")
    return json.loads(match.group(0))

def analyze_frame(frame, use_ai=True):
    """Use a LangChain chat model when configured; otherwise use a deterministic fallback."""
    if use_ai and OPENAI_API_KEY:
        try:
            from langchain_openai import ChatOpenAI
            from langchain_core.messages import SystemMessage, HumanMessage
            model = ChatOpenAI(model=OPENAI_MODEL, temperature=0, api_key=OPENAI_API_KEY)
            prompt = (
                f"Timestamp: {frame['timestamp']}\nLocation: {frame['location']}\n"
                f"Drone altitude: {frame.get('altitude_m')} metres\n"
                f"Frame description: {frame['frame_description']}\n"
                "Analyze this frame and return JSON only."
            )
            response = model.invoke([SystemMessage(content=SYSTEM_PROMPT),
                                     HumanMessage(content=prompt)])
            result = _extract_json(response.content)
            result["analysis_mode"] = f"LangChain + {OPENAI_MODEL}"
            return result
        except Exception as exc:
            result = _heuristic_analysis(frame["frame_description"], frame["timestamp"],
                                         frame["location"], frame.get("simulated_objects"))
            result["analysis_mode"] = f"Heuristic fallback (AI unavailable: {type(exc).__name__})"
            return result
    return _heuristic_analysis(frame["frame_description"], frame["timestamp"],
                               frame["location"], frame.get("simulated_objects"))


def answer_question(question, events):
    """Answer questions using intent-aware historical event retrieval."""

    q = question.lower()

    # 1. Daily activity summary
    if any(word in q for word in ["summarize", "summary", "all activity"]):
        matches = sorted(events, key=lambda e: e["timestamp"])
    
    # 2. Vehicle-related questions
    elif any(word in q for word in [
        "vehicle", "vehicles", "truck", "trucks",
        "car", "cars", "van", "vans", "suv"
    ]):
        vehicle_words = [
            "vehicle", "truck", "car", "van", "suv",
            "ford", "pickup"
        ]

        matches = [
            e for e in events
            if any(word in (
                e["frame_description"] + " " +
                e["event_type"] + " " +
                e["objects_json"]
            ).lower() for word in vehicle_words)
        ]

    # 3. Suspicious activity and midnight questions
    elif any(word in q for word in [
        "suspicious", "midnight", "loitering",
        "loiter", "unusual", "security alert", "night"
    ]):
        matches = [
            e for e in events
            if (
                "person" in e["frame_description"].lower()
                and int(e["timestamp"][11:13]) < 5
            )
        ]

    # 4. General keyword search
    else:
        ignored = {
            "what", "when", "where", "were", "was",
            "the", "all", "show", "tell", "me",
            "about", "today", "how", "many", "did",
            "there", "is", "any", "detected"
        }

        terms = [
            word for word in q.split()
            if word.strip("?.!,") not in ignored
        ]

        matches = [
            e for e in events
            if any(
                term.strip("?.!,") in (
                    e["frame_description"] + " " +
                    e["location"] + " " +
                    e["event_type"] + " " +
                    e["objects_json"]
                ).lower()
                for term in terms
            )
        ]

    if not matches:
        return "No matching events found in the historical drone records."

    # 5. Prepare historical event context
    context = "\n".join(
        f"{e['timestamp']} | {e['location']} | "
        f"{e['event_type']} | {e['frame_description']}"
        for e in matches
    )

    # 6. Optional LangChain-powered answer generation
    from .config import OPENAI_API_KEY, OPENAI_MODEL

    if OPENAI_API_KEY:
        try:
            from langchain_openai import ChatOpenAI

            model = ChatOpenAI(
                model=OPENAI_MODEL,
                temperature=0
            )

            prompt = f"""
            You are a Drone Security Analyst.

            Answer the user's question using only these
            retrieved historical drone events.

            Question: {question}

            Historical events:
            {context}

            Give a clear, concise answer.
            Do not invent information.
            """

            return model.invoke(prompt).content

        except Exception:
            pass

    return (
        f"Found {len(matches)} matching event(s):\n\n"
        + "\n".join(
            f"- {e['timestamp']} at {e['location']}: "
            f"{e['frame_description']}"
            for e in matches
        )
    )
