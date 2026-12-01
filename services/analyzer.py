
import os
import re
import json
import time 
from services.rag_engine import retrieve_context


def generate_with_retry(client, model, prompt, retries=2):
    """
    Retry Gemini when the server is temporarily busy.
    """

    for attempt in range(retries + 1):
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt
            )

        except Exception as exc:
            error_text = str(exc)

            temporary_error = any(
                code in error_text
                for code in [
                    "503",
                    "429",
                    "UNAVAILABLE",
                    "RESOURCE_EXHAUSTED"
                ]
            )

            if not temporary_error or attempt == retries:
                raise

            wait_seconds = 2 ** (attempt + 1)

            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {wait_seconds} seconds..."
            )

            time.sleep(wait_seconds)
# --------------------------------------------------
# 1. Local keyword fallback knowledge base
# --------------------------------------------------

KNOWLEDGE = [
    {
        "topic": "Missing Python package",
        "terms": [
            "modulenotfounderror",
            "no module named",
            "importerror"
        ],
        "guidance": (
            "Check the active Python environment and install the missing "
            "package. For example: python -m pip install requests. "
            "Add the dependency to requirements.txt."
        )
    },
    {
        "topic": "Database connection timeout",
        "terms": [
            "database connection timeout",
            "connection timed out",
            "connection pool exhausted"
        ],
        "guidance": (
            "Check database availability and network connectivity. "
            "Inspect active connections, connection-pool limits, "
            "timeout settings, and whether connections are closed "
            "after use."
        )
    },
    {
        "topic": "HTTP 500 error",
        "terms": [
            "http 500",
            "internal server error",
            "status code 500"
        ],
        "guidance": (
            "Inspect the server-side traceback around the timestamp. "
            "Check recent code or configuration changes, required "
            "environment variables, database calls, and dependency failures."
        )
    },
    {
        "topic": "Permission denied",
        "terms": [
            "permission denied",
            "access is denied",
            "errno 13"
        ],
        "guidance": (
            "Verify the process user and file or directory permissions. "
            "Avoid broad permissions such as 777; grant only the access "
            "required by the application."
        )
    },
    {
        "topic": "Python NoneType error",
        "terms": [
            "nonetype",
            "has no attribute"
        ],
        "guidance": (
            "Check the variable immediately before the attribute access. "
            "It may be None because a lookup returned no result or a "
            "function did not return the expected object. Validate it "
            "and handle the missing-value case."
        )
    },
    {
        "topic": "Key not found",
        "terms": ["keyerror"],
        "guidance": (
            "Check whether the dictionary contains the key before "
            "accessing it. Use dict.get() when a missing key is expected, "
            "or validate the input data."
        )
    },
]


# --------------------------------------------------
# 2. Keyword-based fallback retrieval
# --------------------------------------------------

def retrieve_guidance(log_text):
    text = log_text.lower()
    matches = []

    for item in KNOWLEDGE:
        matched_terms = [
            term for term in item["terms"]
            if term in text
        ]

        if matched_terms:
            matches.append({
                "topic": item["topic"],
                "guidance": item["guidance"],
                "matched_terms": matched_terms
            })

    return matches[:3]


# --------------------------------------------------
# 3. Retrieve context from ChromaDB vector RAG
# --------------------------------------------------

def retrieve_rag_context(log_text):
    """
    Retrieve relevant troubleshooting documents from ChromaDB.

    If RAG retrieval fails, return an empty context so that
    the application can continue using its local fallback.
    """

    try:
        context = retrieve_context(
            query=log_text[:12000],
            top_k=3
        )

        return context or ""

    except Exception as exc:
        print("RAG retrieval failed:", str(exc)[:250])
        return ""


# --------------------------------------------------
# 4. Extract evidence from logs
# --------------------------------------------------


def extract_evidence(log_text):
    lines = [
        line.strip()
        for line in log_text.splitlines()
        if line.strip()
    ]

    important = []

    for line in lines:
        # Ignore empty-incident JSON summaries
        if re.search(
            r"no incidents or errors were found|"
            r"incidents.*empty|"
            r'"count"\s*:\s*0',
            line,
            re.I
        ):
            continue

        if re.search(
            r"error|exception|traceback|failed|timeout|"
            r"denied|critical|fatal|500|exhausted|"
            r"keyerror|modulenotfounderror|database",
            line,
            re.I
        ):
            important.append(line)

    return (important or lines)[:6]


def is_healthy_log(log_text):
    text = log_text.lower()

    error_indicators = [
        "error",
        "exception",
        "traceback",
        "failed",
        "failure",
        "timeout",
        "timed out",
        "critical",
        "fatal",
        "permission denied",
        "http 500",
        "internal server error",
        "keyerror",
        "connection pool exhausted"
    ]

    # If actual error evidence exists, don't classify as healthy
    if any(word in text for word in error_indicators):
        return False

    healthy_indicators = [
        "started successfully",
        "server is listening",
        "health check passed",
        "all services are running",
        "application is healthy",
        "service is healthy",
        "status: healthy",
        "status=healthy"
    ]

    return any(word in text for word in healthy_indicators)


def healthy_log_analysis():
    return {
        "summary": "No incidents or errors were found in the provided logs.",
        "severity": "Low",
        "likely_cause": "No issue detected in the submitted log evidence.",
        "evidence": [
            "The submitted logs contain normal application status messages."
        ],
        "resolution_steps": [
            "No troubleshooting action is required based on these logs.",
            "Continue monitoring the application health and logs."
        ],
        "sources": [],
        "mode": "Local healthy-log detection"
    }
# --------------------------------------------------
# 5. Basic local analysis
# --------------------------------------------------


def basic_analysis(log_text, rag_context=""):
    text = log_text.lower()

    # Check whether the input is an empty incident JSON payload
    empty_incident_payload = False

    try:
        payload = json.loads(log_text)

        if isinstance(payload, dict):
            count = payload.get("count")
            incidents = payload.get("incidents")

            if count == 0 or incidents == []:
                empty_incident_payload = True

    except (json.JSONDecodeError, TypeError):
        pass

    # Handle empty incident payloads separately
    if empty_incident_payload:
        return {
            "summary": "No active incidents were found in the submitted payload.",
            "severity": "Low",
            "likely_cause": "No incident events were included in the input.",
            "evidence": [
                "The submitted payload contains zero incidents."
            ],
            "resolution_steps": [
                "Confirm that the log source contains events for the selected time range.",
                "Check that the log collection pipeline is forwarding events.",
                "Submit a raw error log or a payload containing incident events."
            ],
            "sources": [],
            "mode": "Local analysis"
        }

    matches = retrieve_guidance(log_text)
    evidence = extract_evidence(log_text)

    # Determine severity from the actual log content
    if any(keyword in text for keyword in [
        "fatal",
        "critical",
        "connection pool exhausted",
        "http 500",
        "internal server error"
    ]):
        severity = "High"

    elif any(keyword in text for keyword in [
        "error",
        "exception",
        "traceback",
        "timeout",
        "failed",
        "permission denied"
    ]):
        severity = "Medium"

    else:
        severity = "Low"

    # Use the matched local knowledge base topic
    if matches:
        likely_cause = matches[0]["topic"]

        steps = [
            item["guidance"]
            for item in matches
        ]

        source_names = [
            item["topic"]
            for item in matches
        ]

        summary = (
            "Detected "
            + likely_cause.lower()
            + " from the submitted log evidence."
        )

    elif rag_context:
        likely_cause = (
            "Possible issue identified from retrieved runbook context"
        )

        summary = (
            "Log evidence was analyzed using local ChromaDB RAG."
        )

        steps = [
            "Review the retrieved troubleshooting context.",
            "Compare the suspected cause with the actual log evidence.",
            "Verify the issue using application and system logs."
        ]

        source_names = re.findall(
            r"Source:\s*([^\n]+)",
            rag_context
        )

    else:
        likely_cause = "Could not confidently classify this log"

        summary = (
            "Log received. No matching local troubleshooting rule was found."
        )

        steps = [
            "Review the complete traceback and identify the first application-code line.",
            "Check timestamps, service names, and recent deployments.",
            "Search trusted documentation for the exact error message."
        ]

        source_names = []

    return {
        "summary": summary,
        "severity": severity,
        "likely_cause": likely_cause,
        "evidence": evidence,
        "resolution_steps": steps,
        "sources": source_names,
        "mode": "Local keyword knowledge base",
        "retrieved_context": rag_context
    }



# --------------------------------------------------
# 6. Main log analysis function
# --------------------------------------------------

def analyze_logs(log_text):
    """
    Analyze logs using:
    1. ChromaDB vector retrieval
    2. Gemini LLM analysis
    3. Local fallback if Gemini is unavailable
    """

    # --------------------------------------------------
    # 1. Detect healthy logs first
    # --------------------------------------------------

    if is_healthy_log(log_text):
        return healthy_log_analysis()
    # TEMPORARY TEST: bypass Gemini and RAG
    print("DEBUG: Using local analysis only")

    return basic_analysis(
        log_text,
        rag_context=""
    )
    # --------------------------------------------------
    # 2. Check Gemini API key
    # --------------------------------------------------

    api_key = os.getenv(
        "GEMINI_API_KEY",
        ""
    ).strip()

    # If API key is missing, skip RAG and Gemini
    # Use local analysis directly
    if not api_key:
        print(
            "Gemini key missing. "
            "Skipping RAG and using local analysis."
        )

        return basic_analysis(
            log_text,
            rag_context=""
        )

    # --------------------------------------------------
    # 3. Retrieve RAG context
    # --------------------------------------------------

    rag_context = retrieve_rag_context(log_text)

    # Keyword matching as an additional fallback
    matches = retrieve_guidance(log_text)

    # --------------------------------------------------
    # 4. Gemini analysis
    # --------------------------------------------------

    try:
        from google import genai

        client = genai.Client(
            api_key=api_key
        )

        # Prefer vector RAG context
        if rag_context:
            context = rag_context

        # If RAG is unavailable, use keyword guidance
        elif matches:
            context = "\n\n".join(
                f"Source: {item['topic']}\n"
                f"Guidance: {item['guidance']}"
                for item in matches
            )

        else:
            context = (
                "No matching troubleshooting runbook was found."
            )

        prompt = f"""
You are OpsPilot AI, an IT incident troubleshooting assistant.

Analyze the supplied error logs carefully.

Rules:
- Do not claim that you fixed the software.
- Only infer causes supported by the log evidence.
- Label uncertain causes as possible causes.
- Use the retrieved troubleshooting context.
- Do not invent documentation sources.
- Mention source filenames or topic names when available.
- Do not expose passwords, API keys, tokens, or secrets.
- Give clear, practical troubleshooting steps.
- Severity must be Low, Medium, High, or Critical.

Return valid JSON with exactly these keys:
summary,
severity,
likely_cause,
evidence,
resolution_steps,
sources

ERROR LOGS:
{log_text[:40000]}

RETRIEVED TROUBLESHOOTING CONTEXT:
{context[:15000]}
"""

        model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.8-flash"
        )

        response = generate_with_retry(
            client=client,
            model=model,
            prompt=prompt,
            retries=2
        )

        raw = response.text or ""
        raw = raw.strip()

        # Remove Markdown code fences if returned
        if raw.startswith("```"):
            raw = raw.split(
                "\n",
                1
            )[-1].rsplit(
                "```",
                1
            )[0].strip()

        data = json.loads(raw)

        # Ensure expected fields exist
        data.setdefault(
            "summary",
            "Log analysis completed."
        )

        data.setdefault(
            "severity",
            "Medium"
        )

        data.setdefault(
            "likely_cause",
            "Unknown"
        )

        data.setdefault(
            "evidence",
            extract_evidence(log_text)
        )

        data.setdefault(
            "resolution_steps",
            []
        )

        data.setdefault(
            "sources",
            []
        )

        # Set analysis mode
        data["mode"] = (
            f"Gemini LLM + ChromaDB vector RAG ({model})"
            if rag_context
            else f"Gemini LLM + local knowledge base ({model})"
        )

        return data

    # --------------------------------------------------
    # 5. Local fallback if Gemini fails
    # --------------------------------------------------

    except Exception as exc:

        print(
            "Gemini analysis failed:",
            str(exc)[:250]
        )

        result = basic_analysis(
            log_text,
            rag_context=rag_context
        )

        result["mode"] = (
            "ChromaDB RAG + local fallback "
            "(Gemini request failed)"
            if rag_context
            else "Local fallback (Gemini request failed)"
        )

        result["notice"] = (
            "Gemini could not be reached or returned invalid JSON. "
            "Local analysis was used instead."
        )

        return result