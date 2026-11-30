
import os
import json
import sqlite3
from pathlib import Path
from datetime import datetime

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from services.analyzer import analyze_logs


# --------------------------------------------------
# 1. App configuration
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

load_dotenv(PROJECT_DIR / ".env")

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(PROJECT_DIR / "uploads")

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

ALLOWED_EXTENSIONS = {"txt", "log", "json"}

# SQLite database location
INSTANCE_DIR = PROJECT_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

DATABASE_PATH = INSTANCE_DIR / "incident_history.db"


# --------------------------------------------------
# 2. Database connection
# --------------------------------------------------

def get_db_connection():
    """Create a connection to the incident history database."""

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# 3. Create database table
# --------------------------------------------------

def initialize_database():
    """Create incident history table if it does not exist."""

    with get_db_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analyzed_at TEXT NOT NULL,
                severity TEXT,
                summary TEXT,
                likely_cause TEXT,
                report_json TEXT NOT NULL
            )
        """)

        connection.commit()


# Initialize database when the app starts
initialize_database()


# --------------------------------------------------
# 4. Save incident report
# --------------------------------------------------

def save_incident(result):
    """Save an incident assessment and return its database ID."""

    report_json = json.dumps(
        result,
        ensure_ascii=False
    )

    with get_db_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO incidents (
                analyzed_at,
                severity,
                summary,
                likely_cause,
                report_json
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            result.get("analyzed_at", ""),
            result.get("severity", "Unknown"),
            result.get("summary", ""),
            result.get("likely_cause", ""),
            report_json
        ))

        connection.commit()

        return cursor.lastrowid


# --------------------------------------------------
# 5. Home page
# --------------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")


# --------------------------------------------------
# 6. Analyze incident
# --------------------------------------------------

@app.post("/api/analyze")
def analyze():

    log_text = request.form.get(
        "log_text",
        ""
    ).strip()

    file = request.files.get("log_file")

    # Handle uploaded log file
    if file and file.filename:

        filename = secure_filename(file.filename)

        ext = (
            filename.rsplit(".", 1)[1].lower()
            if "." in filename
            else ""
        )

        if ext not in ALLOWED_EXTENSIONS:
            return jsonify({
                "error": "Upload only .txt, .log, or .json files."
            }), 400

        log_text = file.read().decode(
            "utf-8",
            errors="replace"
        ).strip()

    # Validate input
    if not log_text:
        return jsonify({
            "error": "Paste an error log or upload a log file."
        }), 400

    if len(log_text) > 40000:
        return jsonify({
            "error": "Log is too large. Keep it under 40,000 characters."
        }), 400

    # Analyze logs using RAG + Gemini/local fallback
    result = analyze_logs(log_text)

    result["analyzed_at"] = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # --------------------------------------------------
    # Save only actual incidents to SQLite
    # --------------------------------------------------

    if result.get("mode") != "Local healthy-log detection":

        try:
            incident_id = save_incident(result)

            result["incident_id"] = incident_id

        except sqlite3.Error as exc:

            print(
                "Incident history save failed:",
                str(exc)
            )

            result["history_notice"] = (
                "Incident analyzed, but it could not be saved to history."
            )

    else:
        print(
            "Healthy logs detected. "
            "Skipping incident history save."
        )

    # Return analysis result to frontend
    return jsonify(result)


# --------------------------------------------------
# 7. Get incident history
# --------------------------------------------------

@app.get("/api/history")
def incident_history():

    try:
        with get_db_connection() as connection:

            rows = connection.execute("""
                SELECT
                    id,
                    analyzed_at,
                    severity,
                    summary,
                    likely_cause
                FROM incidents
                ORDER BY id DESC
                LIMIT 50
            """).fetchall()

        incidents = [
            dict(row)
            for row in rows
        ]

        return jsonify({
            "incidents": incidents,
            "count": len(incidents)
        })

    except sqlite3.Error as exc:

        print(
            "Incident history retrieval failed:",
            str(exc)
        )

        return jsonify({
            "error": "Could not retrieve incident history."
        }), 500


# --------------------------------------------------
# 8. Get one incident report
# --------------------------------------------------

@app.get("/api/history/<int:incident_id>")
def get_incident(incident_id):

    try:
        with get_db_connection() as connection:

            row = connection.execute("""
                SELECT report_json
                FROM incidents
                WHERE id = ?
            """, (incident_id,)).fetchone()

        if row is None:
            return jsonify({
                "error": "Incident not found."
            }), 404

        report = json.loads(
            row["report_json"]
        )

        return jsonify(report)

    except (sqlite3.Error, json.JSONDecodeError) as exc:

        print(
            "Incident retrieval failed:",
            str(exc)
        )

        return jsonify({
            "error": "Could not retrieve incident."
        }), 500


# --------------------------------------------------
# 9. Start Flask
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        port=int(os.getenv("PORT", "5000"))
    )
