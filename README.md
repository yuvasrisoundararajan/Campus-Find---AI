# CampusFind AI — AI Around Campus prototype

A small Flask + SQLite educational prototype for reporting lost/found items and suggesting possible matches.

## Features
- Dashboard with lost/found report counts
- Submit lost and found reports
- Optional image upload (PNG/JPG/JPEG/WEBP)
- AI-assisted text and attribute matching
- Match explanations
- Claim-verification request workflow
- Sample found-item reports for demonstration

## Important honesty note
The current matching engine is a lightweight text-overlap and weighted-rule baseline. It is suitable for demonstrating an AI-assisted matching concept, but it is not a trained deep-learning model and does not perform image recognition. Photos are stored as supporting evidence only. Do not describe the prototype as having computer vision unless you separately implement and test it.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (optional but recommended).
4. Install dependencies:

   `pip install -r requirements.txt`

5. Start the app:

   `python app.py`

6. Open `http://127.0.0.1:5000` in your browser.

The SQLite database is created automatically. The app starts with three clearly illustrative sample found-item reports. Delete the `campusfind.db` file if you want to reset the demo data.

## Files
- `app.py` — Flask routes, database and matching logic
- `templates/` — web pages
- `static/style.css` — responsive design
- `static/uploads/` — locally uploaded demo photos
- `presentation_outline.md` — slide-by-slide content and speaker notes
- `fieldwork_worksheet.md` — observation and interview worksheet
- `obs_video_script.md` — recording plan and script

## Privacy and deployment warning
This is a classroom prototype, not a production service. Before real deployment, add authentication, moderation, rate limiting, secure file validation/scanning, data-retention rules, HTTPS, CSRF protection, administrator access controls, audit logs and an approved campus handover process. Do not upload real student ID cards, personal phone numbers, faces or sensitive ownership details. Do not expose private claim notes publicly.

## Running with Docker

### Requirements
- Docker
- Docker Compose

### Start the application

Run this command in the project directory:

```bash
docker compose up --build
```

Open your browser and visit:

http://localhost:8080

### Stop the application

```bash
docker compose down
```

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Docker
- Docker Compose

## Environment Variables

- PORT: Application port (default: 5000)

No API key is currently required by this Docker configuration.
