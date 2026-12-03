from datetime import datetime, timedelta

def generate_demo_mission():
    """Create deterministic telemetry + text-described frames for a demo mission."""
    start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    samples = [
        ("00:01", "Main Gate", 18, "A person is standing near the main gate and remains in the same area.", "person"),
        ("00:03", "Main Gate", 18, "The same person is still standing near the main gate after two minutes.", "person"),
        ("08:15", "Driveway", 25, "A blue Ford F150 pickup truck enters the property through the driveway.", "vehicle"),
        ("08:22", "Garage", 22, "A blue Ford F150 pickup truck is parked near the garage.", "vehicle"),
        ("12:00", "Garage", 20, "A delivery van stops near the garage and a person unloads a package.", "person, vehicle, package"),
        ("18:40", "Perimeter", 30, "A person walks along the outer perimeter fence.", "person"),
        ("21:10", "Main Gate", 18, "A white SUV enters through the main gate.", "vehicle"),
        ("22:05", "Parking", 16, "A person walks from the parking area toward the building entrance.", "person"),
    ]
    results = []
    for i, (clock, location, altitude, description, objects) in enumerate(samples, start=1):
        ts = datetime.strptime(clock, "%H:%M").replace(
            year=start.year, month=start.month, day=start.day
        )
        results.append({
            "drone_id": "DRONE-01",
            "timestamp": ts.isoformat(timespec="seconds"),
            "location": location,
            "latitude": 17.4948 + i * 0.0001,
            "longitude": 78.3996 + i * 0.0001,
            "altitude_m": altitude,
            "frame_number": i,
            "frame_description": description,
            "simulated_objects": [x.strip() for x in objects.split(",")]
        })
    return results

def generate_custom_frame(description, location="Main Gate", clock=None):
    now = datetime.now()
    if clock:
        hour, minute = map(int, clock.split(":"))
        now = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return {
        "drone_id": "DRONE-01",
        "timestamp": now.isoformat(timespec="seconds"),
        "location": location,
        "latitude": 17.4948,
        "longitude": 78.3996,
        "altitude_m": 20.0,
        "frame_number": 1,
        "frame_description": description,
        "simulated_objects": []
    }
