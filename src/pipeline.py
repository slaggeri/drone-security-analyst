import json
from .analyzer import analyze_frame
from .alerts import evaluate_alerts
from .database import insert_frame, insert_alert

def process_frame(frame, use_ai=True):
    analysis = analyze_frame(frame, use_ai=use_ai)
    record = {
        **frame,
        "analysis": analysis.get("summary", ""),
        "objects_json": json.dumps(analysis.get("objects", [])),
        "event_type": analysis.get("event_type", "Observation"),
        "severity": analysis.get("severity", "Low")
    }
    frame_id = insert_frame(record)
    alerts = evaluate_alerts(frame, analysis)
    for alert in alerts:
        insert_alert(frame_id, frame["timestamp"], alert["severity"],
                     alert["title"], alert["message"])
    return {"frame_id": frame_id, "frame": record, "analysis": analysis, "alerts": alerts}
