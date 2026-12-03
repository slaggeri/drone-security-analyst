import unittest
from src.analyzer import analyze_frame
from src.alerts import evaluate_alerts

class DroneSecurityTests(unittest.TestCase):
    def make_frame(self, description, timestamp="2026-12-01T00:01:00", location="Main Gate"):
        return {"drone_id": "DRONE-TEST", "timestamp": timestamp,
                "location": location, "altitude_m": 18,
                "frame_description": description, "simulated_objects": []}

    def test_truck_identified(self):
        frame = self.make_frame("A blue Ford F150 pickup truck enters the driveway.",
                                "2026-12-01T12:00:00", "Driveway")
        result = analyze_frame(frame, use_ai=False)
        self.assertEqual(result["event_type"], "Vehicle")
        self.assertTrue(any("truck" in x for x in result["objects"]))

    def test_midnight_loitering_alert(self):
        frame = self.make_frame("A person is standing near the main gate and remains in the same area.")
        analysis = analyze_frame(frame, use_ai=False)
        alerts = evaluate_alerts(frame, analysis)
        self.assertTrue(any(a["severity"] == "High" for a in alerts))

    def test_daytime_person_does_not_trigger_night_alert(self):
        frame = self.make_frame("A person is standing near the main gate.",
                                "2026-12-01T14:00:00")
        analysis = analyze_frame(frame, use_ai=False)
        alerts = evaluate_alerts(frame, analysis)
        self.assertFalse(any("night hours" in a["title"] for a in alerts))

    def test_delivery_classification(self):
        frame = self.make_frame("A delivery van stops and a person unloads a package.",
                                "2026-12-01T12:00:00", "Garage")
        result = analyze_frame(frame, use_ai=False)
        self.assertEqual(result["event_type"], "Delivery")

if __name__ == "__main__":
    unittest.main()
