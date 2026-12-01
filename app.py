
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
# 3. Create and update database table
# --------------------------------------------------

def initialize_database():
    """Create the history table and add new columns if needed."""

    with get_db_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analyzed_at TEXT NOT NULL,
                severity TEXT,
                summary TEXT,
                likely_cause TEXT,
                report_json TEXT NOT NULL,
                project_name TEXT NOT NULL DEFAULT 'Untitled project',
                log_text TEXT NOT NULL DEFAULT ''
            )
        """)

        # Check existing database columns
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(incidents)"
            ).fetchall()
        }

        # Add project_name to an older database
        if "project_name" not in columns:
            connection.execute("""
                ALTER TABLE incidents
                ADD COLUMN project_name TEXT
                NOT NULL DEFAULT 'Untitled project'
            """)

        # Add log_text to an older database
        if "log_text" not in columns:
            connection.execute("""
                ALTER TABLE incidents
                ADD COLUMN log_text TEXT
                NOT NULL DEFAULT ''
            """)

        connection.commit()


initialize_database()


# --------------------------------------------------
# 4. Save incident report
# --------------------------------------------------

def save_incident(result):
    """Save an incident and return its database ID."""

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
                report_json,
                project_name,
                log_text
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            result.get("analyzed_at", ""),
            result.get("severity", "Unknown"),
            result.get("summary", ""),
            result.get("likely_cause", ""),
            report_json,
            result.get("project_name", "Untitled project"),
            result.get("log_text", "")
        ))

        connection.commit()

        return cursor.lastrowid


# --------------------------------------------------
# 5. Home page
# --------------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")

@app.route("/history")
def history_page():
    return render_template("history.html")

# --------------------------------------------------
# 6. Analyze incident
# --------------------------------------------------

@app.post("/api/analyze")
def analyze():

    project_name = request.form.get(
        "project_name",
        ""
    ).strip()

    log_text = request.form.get(
        "log_text",
        ""
    ).strip()

    file = request.files.get("log_file")

    # Validate project name
    if not project_name:
        return jsonify({
            "error": "Please enter a project name."
        }), 400

    if len(project_name) > 100:
        return jsonify({
            "error": "Project name must be 100 characters or less."
        }), 400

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

    # Validate logs
    if not log_text:
        return jsonify({
            "error": "Paste an error log or upload a log file."
        }), 400

    if len(log_text) > 40000:
        return jsonify({
            "error": "Log is too large. Keep it under 40,000 characters."
        }), 400

    # Analyze logs
    result = analyze_logs(log_text)

    result["project_name"] = project_name
    result["log_text"] = log_text

    result["analyzed_at"] = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # Save actual incidents to history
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

    return jsonify(result)


# --------------------------------------------------
# 7. Get project history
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
                    likely_cause,
                    project_name,
                    log_text,
                    report_json
                FROM incidents
                ORDER BY id DESC
                LIMIT 50
            """).fetchall()

        incidents = []

        for row in rows:

            incident = dict(row)

            # Get saved analysis suggestions
            try:
                report = json.loads(
                    incident.get("report_json") or "{}"
                )
            except json.JSONDecodeError:
                report = {}

            incident["resolution_steps"] = report.get(
                "resolution_steps",
                []
            )

            # Remove full JSON from the history list response
            incident.pop("report_json", None)

            incidents.append(incident)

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



@app.delete("/api/history/<int:incident_id>")
def delete_incident(incident_id):
    conn = get_db_connection()

    try:
        cursor = conn.execute(
            "DELETE FROM incidents WHERE id = ?",
            (incident_id,)
        )

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Incident not found"}), 404

        return jsonify({
            "success": True,
            "message": "Incident deleted successfully"
        })

    finally:
        conn.close()





# --------------------------------------------------
# 9. Start Flask
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        port=int(os.getenv("PORT", "5000"))
    )
