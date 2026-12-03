import json
from datetime import datetime
import pandas as pd
import streamlit as st

from src.vlm import analyze_image_structured
from src.database import init_db, get_frames, get_alerts, search_frames, acknowledge_alert, clear_all
from src.simulator import generate_demo_mission, generate_custom_frame
from src.pipeline import process_frame
from src.analyzer import answer_question
from src.config import OPENAI_API_KEY

st.set_page_config(page_title="Drone Security Analyst", page_icon="🚁", layout="wide")
init_db()

st.title("🚁 Drone Security Analyst Agent")
st.caption("AI-assisted monitoring prototype for a docked drone protecting a fixed property.")

with st.sidebar:
    st.header("Mission controls")
    st.write("**Drone:** DRONE-01")
    st.write("**Monitoring mode:** Simulated telemetry")
    st.write(f"**AI analysis:** {'LangChain enabled' if OPENAI_API_KEY else 'Heuristic fallback'}")
    st.divider()
    if st.button("▶ Run demo mission", use_container_width=True, type="primary"):
        count = 0
        for frame in generate_demo_mission():
            process_frame(frame, use_ai=True)
            count += 1
        st.success(f"Processed {count} simulated frames.")
        st.rerun()
    if st.button("🧹 Clear event database", use_container_width=True):
        clear_all()
        st.rerun()
    st.caption("Demo data is simulated. It is not a live drone feed.")

frames = get_frames()
alerts = get_alerts()
high_alerts = sum(1 for a in alerts if a["severity"] == "High" and not a["acknowledged"])
col1, col2, col3, col4 = st.columns(4)
col1.metric("Indexed frames", len(frames))
col2.metric("Security alerts", len(alerts))
col3.metric("High priority", high_alerts)
col4.metric("Drone status", "Simulated")

tab_overview, tab_events, tab_alerts, tab_ask, tab_ingest, tab_vlm = st.tabs(
    ["Overview", "Event history", "Alerts", "Ask the agent",
     "Add a frame", "AI Vision Analysis"]
)

with tab_overview:
    st.subheader("Daily activity summary")
    if not frames:
        st.info("No events yet. Select **Run demo mission** in the sidebar to populate the dashboard.")
    else:
        df = pd.DataFrame(frames)
        df["date"] = df["timestamp"].str[:10]
        selected_date = st.selectbox("Activity date", sorted(df["date"].unique(), reverse=True))
        day = df[df["date"] == selected_date]
        event_counts = day["event_type"].value_counts().rename_axis("Event type").reset_index(name="Count")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Events by type**")
            st.bar_chart(event_counts.set_index("Event type"))
        with c2:
            st.markdown("**Events by location**")
            st.bar_chart(day["location"].value_counts())
        st.markdown("**AI-generated activity digest**")
        descriptions = [f"{r['timestamp'][11:16]} — {r['location']}: {r['frame_description']}"
                        for _, r in day.sort_values("timestamp").iterrows()]
        st.write(f"On {selected_date}, the system indexed {len(day)} frames across "
                 f"{day['location'].nunique()} locations. " + " ".join(descriptions[:8]))
        st.markdown("**Latest observations**")
        st.dataframe(day[["timestamp", "location", "event_type", "severity",
                          "frame_description"]].sort_values("timestamp", ascending=False),
                     use_container_width=True, hide_index=True)

with tab_events:
    st.subheader("Timestamp-indexed frame search")
    qcol, lcol, ecol = st.columns([2, 1, 1])
    query = qcol.text_input("Search objects or descriptions", placeholder="e.g. blue truck")
    locations = ["All locations"] + sorted({f["location"] for f in frames})
    event_types = ["All events"] + sorted({f["event_type"] for f in frames})
    location = lcol.selectbox("Location", locations)
    event_type = ecol.selectbox("Event type", event_types)
    results = search_frames(query, location, event_type)
    st.caption(f"{len(results)} matching indexed frame(s)")
    if results:
        for item in results:
            with st.expander(f"{item['timestamp']} | {item['location']} | {item['event_type']}"):
                st.write(item["frame_description"])
                st.write("**Objects:**", ", ".join(json.loads(item["objects_json"] or "[]")))
                st.write("**Analysis:**", item["analysis"])
                st.write("**Drone:**", item["drone_id"], "| **Altitude:**", item["altitude_m"], "m")
    else:
        st.info("No matching frames found.")

with tab_alerts:
    st.subheader("Security alert centre")
    if not alerts:
        st.success("No alerts recorded.")
    for alert in alerts:
        with st.container(border=True):
            a, b = st.columns([4, 1])
            a.markdown(f"**{alert['title']}**")
            a.write(alert["message"])
            a.caption(f"{alert['timestamp']} · {alert['severity']} · "
                      f"{'Acknowledged' if alert['acknowledged'] else 'Open'}")
            if not alert["acknowledged"] and b.button("Acknowledge", key=f"ack_{alert['id']}"):
                acknowledge_alert(alert["id"])
                st.rerun()

with tab_ask:
    st.subheader("Ask questions about recorded activity")
    st.caption("Answers are grounded in the stored event history. Configure OPENAI_API_KEY for LLM-based responses.")
    question = st.text_input("Your question", placeholder="What vehicles entered the property?")
    if st.button("Ask agent"):
        if question.strip():
            answer = answer_question(question, get_frames(limit=500))
            st.markdown(answer)
        else:
            st.warning("Enter a question first.")

with tab_ingest:
    st.subheader("Simulate a new observation")
    with st.form("frame_form"):
        description = st.text_area("Frame description",
            value="A person is standing near the main gate and remains in the same area.")
        location_new = st.selectbox("Observed location",
            ["Main Gate", "Driveway", "Garage", "Perimeter", "Parking"])
        clock = st.text_input("Time (24-hour HH:MM)", value=datetime.now().strftime("%H:%M"))
        submitted = st.form_submit_button("Analyze and store frame")
    if submitted:
        try:
            datetime.strptime(clock, "%H:%M")
            result = process_frame(generate_custom_frame(description, location_new, clock))
            st.success(f"Frame indexed with ID {result['frame_id']}.")
            st.json(result["analysis"])
            if result["alerts"]:
                st.warning(f"{len(result['alerts'])} alert(s) generated.")
            st.rerun()
        except ValueError:
            st.error("Please enter time in HH:MM format.")

st.divider()
st.caption("Prototype only: verify alerts with a human operator. Do not use as the sole basis for emergency or law-enforcement action.")



with tab_vlm:
    st.subheader("AI Vision Analysis")
    st.write("Upload a drone image, analyze it, and save the results to the database.")

    uploaded_image = st.file_uploader(
        "Upload drone image",
        type=["jpg", "jpeg", "png"],
        key="drone_image_upload"
    )

    if uploaded_image is not None:
        st.image(
            uploaded_image,
            caption="Uploaded drone frame",
            use_container_width=True
        )

        st.markdown("### Frame details")

        image_location = st.selectbox(
            "Image location",
            ["Main Gate", "Driveway", "Garage", "Perimeter", "Parking"],
            key="vlm_location"
        )

        image_clock = st.text_input(
            "Capture time (24-hour HH:MM)",
            value=datetime.now().strftime("%H:%M"),
            key="vlm_clock"
        )

        if st.button("Analyze and Save Image", type="primary"):
            try:
                datetime.strptime(image_clock, "%H:%M")

                with st.spinner("Hugging Face AI is analyzing the image..."):

                    # Step 1: Analyze actual image using SmolVLM
                    vlm_result = analyze_image(uploaded_image)

                    # Step 2: Convert VLM description into a drone frame
                    frame = generate_custom_frame(
                        vlm_result,
                        image_location,
                        image_clock
                    )

                    # Step 3: Process and save using existing pipeline
                    saved_result = process_frame(
                        frame,
                        use_ai=False
                    )

                    # Step 4: Preserve results across dashboard refresh
                    st.session_state["last_vlm_result"] = {
                        "description": vlm_result,
                        "frame_id": saved_result["frame_id"],
                        "analysis": saved_result["analysis"],
                        "alerts": saved_result["alerts"]
                    }

                # Refresh dashboard so metrics and history update
                st.rerun()

            except ValueError:
                st.error("Enter capture time in HH:MM format.")

            except Exception as e:
                st.error(f"Image processing failed: {e}")

    # Display the latest saved VLM result
    if "last_vlm_result" in st.session_state:
        result = st.session_state["last_vlm_result"]

        st.success(
            f"Image successfully analyzed and saved! Frame ID: {result['frame_id']}"
        )

        st.subheader("Hugging Face VLM Description")
        st.write(result["description"])

        st.subheader("Extracted Event Information")
        st.json(result["analysis"])

        st.subheader("Security Alerts")

        if result["alerts"]:
            for alert in result["alerts"]:
                st.warning(
                    f"{alert['severity']}: {alert['title']}\n\n"
                    f"{alert['message']}"
                )
        else:
            st.info("No security alerts generated for this image.")

        st.info(
            "Open Event History to view the saved image analysis. "
            "Open Alerts to review generated security alerts."
        )
