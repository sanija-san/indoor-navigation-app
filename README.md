# Indoor Navigation Demo (No GPS / No Real-Time Tracking)

This is a simple indoor navigation website built with **Python (Flask)**, **HTML**, **CSS**, and **JavaScript**.

- **No GPS / no live tracking**: the app uses a predefined indoor layout with fixed paths and distances.
- **Text-to-speech**: turn-by-turn directions are spoken using the browser's Web Speech API.

## Features

- Choose **start** and **destination** points on a simple floor plan (Entrance, Lobby, Corridor A, Room 101, Room 102, Staircase, Cafeteria).
- Backend computes the **shortest path** over a predefined graph (Dijkstra on a very small map).
- Shows:
  - Ordered list of **steps** with human‑readable instructions.
  - **Total distance** in meters.
  - Optional **spoken directions**.

## Project Structure

- `app.py` – Flask backend, indoor graph, shortest-path logic and `/route` API.
- `templates/index.html` – main page UI.
- `static/styles.css` – layout, floor map styling and visual design.
- `static/app.js` – form handling, route fetching and text-to-speech.
- `requirements.txt` – Python dependencies.

## How to Run

1. **Create and activate a virtual environment** (recommended):

   ```bash
   cd C:\Users\LENOVO\democ
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Flask app**:

   ```bash
   python app.py
   ```

4. Open a browser and go to:

   `http://127.0.0.1:5000/`

## Notes

- Text‑to‑speech relies on the browser's support for the **Web Speech API** (works in most modern desktop browsers).
- The floor layout is intentionally simple and hard-coded to keep the focus on the navigation and TTS logic.
