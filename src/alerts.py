def evaluate_alerts(frame, analysis, previous_frames=None):
    """Apply transparent, configurable starter rules to analyzed events."""
    alerts = []
    timestamp = frame["timestamp"]
    hour = int(timestamp[11:13])
    minute = int(timestamp[14:16])
    description = frame["frame_description"].lower()
    objects = [str(x).lower() for x in analysis.get("objects", [])]

    if ("person" in objects or "person" in description) and 0 <= hour < 5:
        if any(term in description for term in ["standing", "loiter", "remain", "same area"]):
            alerts.append({
                "severity": "High",
                "title": "Person detected near property during night hours",
                "message": (f"Person observed at {frame['location']} at "
                            f"{hour:02d}:{minute:02d}. Review the frame and verify "
                            "whether the activity is authorized.")
            })

    if analysis.get("severity") == "High" and not alerts:
        alerts.append({
            "severity": "High",
            "title": "High-severity activity detected",
            "message": f"{analysis.get('summary', frame['frame_description'])} "
                       f"Location: {frame['location']}."
        })

    if "restricted" in description or "unauthorized" in description:
        alerts.append({
            "severity": "Medium",
            "title": "Possible restricted-area activity",
            "message": f"Review reported activity at {frame['location']}."
        })
    return alerts
