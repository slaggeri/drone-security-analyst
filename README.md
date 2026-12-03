# Drone Security Analyst Agent

A functional prototype for a docked drone monitoring a fixed property. It ingests simulated drone telemetry and text-described video frames, analyzes observations, stores timestamp-indexed events in SQLite, generates rule-based alerts, and supports natural-language questions over historical events.

> **Important:** The included mission is simulated. This is a prototype, not a certified security or emergency-response system. Human review is required.

## Features

- Simulated drone ID, timestamp, location, coordinates and altitude.
- Frame analysis through a LangChain chat model when an OpenAI API key is configured.
- Deterministic heuristic fallback so the prototype runs without paid API access.
- Object and event classification.
- SQLite frame index with timestamp, location, event type and object text.
- Night-time person activity and restricted-area alert rules.
- Historical search and question answering.
- Daily activity dashboard and summary.
- OpenCV utility for sampling frames from a local video.
- Unit tests for vehicle detection, delivery classification and night-time alerts.

## Architecture

1. **Input/simulation:** `src/simulator.py` creates telemetry and frame descriptions.
2. **Analysis:** `src/analyzer.py` calls LangChain when configured, otherwise uses a transparent local fallback.
3. **Rules:** `src/alerts.py` evaluates security rules.
4. **Persistence:** `src/database.py` stores frames and alerts in SQLite.
5. **Orchestration:** `src/pipeline.py` connects analysis, alerting and storage.
6. **UI:** `app.py` provides Streamlit dashboard, event search, alert centre and agent Q&A.

See `docs/architecture.png` and `docs/feature_spec.md`.

## Setup

Python 3.10+ recommended.

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

### Optional AI configuration

Open `.env` and set:

```env
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-4o-mini
```

Without an API key, the app still works using the local heuristic analyzer. The heuristic mode is useful for repeatable testing; it is not a Vision Language Model.

## Run

From the project root:

```bash
streamlit run app.py
```

1. Click **Run demo mission** in the sidebar.
2. Open **Overview** to see the daily activity summary.
3. Open **Event history** and search for `blue truck`.
4. Open **Alerts** to inspect and acknowledge alerts.
5. Open **Ask the agent** and ask: `What vehicles were seen?`
6. Use **Add a frame** to submit a custom observation.

The SQLite database is created automatically at `data/drone_security.db`.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## OpenCV video sampling utility

`src/video_utils.py` samples frames from a local video file at a configurable interval. This utility is a starting point for connecting actual video to a vision model. The demo dashboard uses text-described frames as explicitly allowed by the assignment.

## Alert logic

- A person described as standing, loitering, remaining, or staying in the same area between 00:00 and 04:59 generates a High alert.
- Explicit restricted/unauthorized-area language generates a Medium alert.
- Other observations are logged without automatically escalating.

These are example rules and must be adapted to the property owner's operating policy. A single frame cannot prove intent or establish that a person is unauthorized.

## AI-assisted development disclosure

AI coding assistance can be used for architecture exploration, scaffolding, implementation suggestions, test design, debugging and documentation. Review every generated change and run the tests before submission. In your report, accurately state which tools you personally used and which portions you modified; do not claim use of a tool you did not use.

## Assignment submission checklist

- [ ] Run the app and capture a screen recording with your own voiceover.
- [ ] Demonstrate frame processing, event search, alerts, historical Q&A and daily summary.
- [ ] Run tests and include the actual test output in your report.
- [ ] Review and personalize the feature spec and report.
- [ ] Create a **private** GitHub repository and push this project.
- [ ] Add `assignments@flytbase.com` as a repository collaborator.
- [ ] Prepare the PDF report and link the demo video with view access.
- [ ] Never commit `.env` or expose API keys.

## Known limitations / next steps

- The demo input is simulated text, not a live drone stream.
- The optional LangChain integration currently analyzes the supplied frame description. For true visual analysis, pass extracted image frames to a vision-capable model using image content blocks.
- Tracking the same physical object across cameras/frames, license-plate recognition, calibrated geofencing, authentication, multi-drone coordination, and production alert delivery are not implemented.
- Improve temporal reasoning by grouping observations into tracks and adding explicit time-window queries.

