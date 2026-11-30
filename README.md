# OpsPilot AI — Incident Intelligence

**AI-powered incident troubleshooting workspace built with Flask, RAG, ChromaDB, and Gemini.**

OpsPilot AI helps developers understand application errors and troubleshoot incidents by analyzing log messages, retrieving relevant technical guidance, and suggesting practical next steps.

## Features

- **Log Analysis:** Paste error logs or upload `.txt`, `.log`, and `.json` files.
- **RAG-Based Troubleshooting:** Retrieve relevant guidance from a technical knowledge base using ChromaDB.
- **AI-Powered Analysis:** Optionally use Gemini to generate incident explanations and troubleshooting recommendations.
- **Local Fallback:** Continue analyzing logs using local rules when the Gemini API is unavailable.
- **Severity Detection:** Identify potential incident severity, including High and Medium.
- **Evidence Extraction:** Highlight important error messages and log evidence.
- **Incident History:** Save and review analyzed incidents using SQLite.
- **Healthy Log Detection:** Identify logs that do not contain recognizable errors.
- **File Upload Validation:** Support log files up to 5 MB.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application |
| ChromaDB | Vector database for retrieval |
| RAG | Retrieve relevant troubleshooting knowledge |
| Gemini API | Optional AI-generated analysis |
| SQLite | Incident history storage |
| HTML, CSS, JavaScript | Frontend |

## How It Works

1. The user pastes an error log or uploads a log file.
2. OpsPilot identifies important error patterns and evidence.
3. The RAG engine retrieves relevant troubleshooting information from the knowledge base.
4. The analyzer generates an incident assessment using the retrieved context.
5. Gemini may provide an AI-generated explanation when configured.
6. Local fallback rules are used when the AI service is unavailable.
7. Incident results can be saved and reviewed in the history section.

## Project Structure

```text
OpsPilot-AI/
├── app.py
├── requirements.txt
├── render.yaml
├── .env.example
├── .gitignore
├── README.md
├── knowledge/
│   ├── database.md
│   ├── http_errors.md
│   └── python_errors.md
├── services/
│   ├── analyzer.py
│   └── rag_engine.py
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/saritha922/OpsPilot-AI.git
cd OpsPilot-AI
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and configure your Gemini API key if you want AI-powered analysis.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=your_available_gemini_model
```

Keep your actual API key private. Never commit your `.env` file to GitHub.

### 5. Start the application

```bash
python app.py
```

Open the application in your browser:

http://127.0.0.1:5000

## Deployment

The application can be deployed as a web service using Render.

1. Connect the GitHub repository to Render.
2. Configure the build command:

```bash
pip install -r requirements.txt
```

3. Configure the start command:

```bash
gunicorn app:app
```

4. Add the required environment variables in the Render dashboard.
5. Deploy and test the application using the generated public URL.

**Deployment note:** SQLite incident history and locally stored ChromaDB data may not persist across deployments or restarts on ephemeral hosting. Configure persistent storage or an external database/vector store for reliable long-term storage.

## Security and Limitations

- Do not upload passwords, API keys, access tokens, private customer data, or confidential logs.
- When Gemini is configured, submitted log content and retrieved troubleshooting context may be sent to the Gemini API for analysis.
- AI-generated recommendations should be reviewed before applying them.
- OpsPilot AI is a learning and portfolio prototype, not a production incident response platform.

## Future Improvements

- Improve document chunking and embedding-based retrieval.
- Add persistent cloud database and vector storage.
- Add incident grouping and status tracking.
- Add postmortem report generation.
- Integrate with monitoring and ticketing systems.

## Author

**Saritha Nayikanti**

GitHub: https://github.com/saritha922

