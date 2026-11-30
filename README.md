# OpsPilot AI — Incident Management & Troubleshooting

A starter Flask application that accepts error logs, detects common patterns, retrieves troubleshooting guidance from a small local knowledge base, and optionally uses Gemini (LLM) to generate a grounded incident assessment.

## Features in this starter
- Paste logs or upload `.txt`, `.log`, or `.json` files
- Basic severity estimation and evidence extraction
- Retrieval of matching troubleshooting guidance (starter RAG-style retrieval)
- Optional Gemini LLM analysis using retrieved context
- Dashboard showing likely cause, evidence, suggested steps, and source topics
- Works without a Gemini key using local fallback rules

> This is a learning prototype, not production incident response software. Verify AI suggestions before applying them. Do not upload secrets, credentials, private customer data, or proprietary logs without permission.

## Run locally (Windows / PowerShell)
1. Extract the ZIP and open the folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`. Add your Gemini API key if you want LLM responses. Without a key, local troubleshooting rules still work.
5. Start:
   ```powershell
   python app.py
   ```
6. Open `http://127.0.0.1:5000`

## Test quickly
Click **Load demo error**, then **Analyze incident**. Or paste a Python traceback or upload a log file.

## Gemini configuration
Set `GEMINI_API_KEY` in `.env`. Keep the key private and never commit `.env` to GitHub. The app sends the submitted log text and matched guidance to the Gemini API when configured. Review and redact sensitive data before submitting.

The configured model name is in `GEMINI_MODEL`; use a model currently available to your Google AI API account.

## Deploy to Render
1. Push this project to a GitHub repository.
2. Create a Render Web Service from that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variables `GEMINI_API_KEY` and optionally `GEMINI_MODEL`.
6. Deploy and test the live URL.

The included `render.yaml` can help configure the service. Render free instances may sleep when idle. This starter does not use a persistent database yet.

## Next development milestones
1. Replace keyword retrieval with document chunking, embeddings, and PostgreSQL/pgvector.
2. Add user authentication and incident history.
3. Add log ingestion API and a demo service that sends events.
4. Add incident grouping, status updates, and postmortem generation.
5. Add ticket integration only after the core workflow is reliable.
