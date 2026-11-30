
import os
import hashlib
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types


# --------------------------------------------------
# 1. Project paths and environment variables
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

EMBEDDING_MODEL = "gemini-embedding-001"
COLLECTION_NAME = "opspilot_runbooks"

KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"
CHROMA_DIR = PROJECT_ROOT / "chroma_db"


# --------------------------------------------------
# 2. Initialize Gemini and ChromaDB
# --------------------------------------------------

def get_gemini_client():
    """Create Gemini client using API key from .env."""

    if not API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing. Please check your .env file."
        )

    return genai.Client(api_key=API_KEY)


chroma_client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

collection = chroma_client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


# --------------------------------------------------
# 3. Generate embeddings
# --------------------------------------------------

def get_embedding(text, task_type="RETRIEVAL_DOCUMENT"):
    """Convert text into a vector embedding using Gemini."""

    client = get_gemini_client()

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    return response.embeddings[0].values


# --------------------------------------------------
# 4. Split knowledge files into chunks
# --------------------------------------------------

def split_into_chunks(text, max_chars=1000):
    """Split Markdown text into smaller chunks."""

    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        if len(current_chunk) + len(paragraph) <= max_chars:

            if current_chunk:
                current_chunk += "\n\n"

            current_chunk += paragraph

        else:

            if current_chunk:
                chunks.append(current_chunk)

            current_chunk = paragraph

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


# --------------------------------------------------
# 5. Index knowledge files into ChromaDB
# --------------------------------------------------

def index_knowledge(rebuild=False):
    """Create embeddings and save knowledge in ChromaDB."""

    global collection

    # If already indexed, avoid duplicate indexing
    if collection.count() > 0 and not rebuild:

        print(
            f"Knowledge already indexed: {collection.count()} chunks"
        )

        return

    # Delete old collection when rebuilding
    if rebuild:

        try:
            chroma_client.delete_collection(
                name=COLLECTION_NAME
            )

        except Exception:
            pass

        collection = chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    # Check knowledge folder
    if not KNOWLEDGE_DIR.exists():

        raise FileNotFoundError(
            f"Knowledge folder not found: {KNOWLEDGE_DIR}"
        )

    files = list(KNOWLEDGE_DIR.glob("*.md"))

    if not files:

        raise FileNotFoundError(
            "No Markdown files found inside the knowledge folder."
        )

    ids = []
    documents = []
    metadatas = []
    embeddings = []

    print("Indexing knowledge files...")

    for file_path in files:

        text = file_path.read_text(
            encoding="utf-8"
        )

        chunks = split_into_chunks(text)

        for chunk_number, chunk in enumerate(chunks):

            chunk_id = hashlib.md5(
                f"{file_path.name}-{chunk_number}-{chunk}".encode(
                    "utf-8"
                )
            ).hexdigest()

            embedding = get_embedding(
                chunk,
                task_type="RETRIEVAL_DOCUMENT"
            )

            ids.append(chunk_id)
            documents.append(chunk)

            metadatas.append({
                "source": file_path.name,
                "chunk": chunk_number
            })

            embeddings.append(embedding)

    if not documents:

        print("No knowledge chunks found.")

        return

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )

    print(
        f"Successfully indexed {len(documents)} knowledge chunks."
    )


# --------------------------------------------------
# 6. Retrieve relevant knowledge
# --------------------------------------------------

def retrieve_context(query, top_k=3):
    """Find the most relevant knowledge chunks for a query."""

    if not query or not query.strip():
        return ""

    # IMPORTANT:
    # Do not index knowledge during a live request.
    # Render may have an empty ChromaDB database because
    # the database folder is not included in GitHub.
    # Return empty context so analyzer.py can use its
    # local troubleshooting fallback.

    if collection.count() == 0:

        print(
            "Knowledge base is empty. Using local fallback."
        )

        return ""

    query_embedding = get_embedding(
        query,
        task_type="RETRIEVAL_QUERY"
    )

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas"]
    )

    documents = results.get(
        "documents",
        [[]]
    )[0]

    metadatas = results.get(
        "metadatas",
        [[]]
    )[0]

    context_parts = []

    for document, metadata in zip(
        documents,
        metadatas
    ):

        source = metadata.get(
            "source",
            "Unknown source"
        )

        context_parts.append(
            f"Source: {source}\n{document}"
        )

    return "\n\n---\n\n".join(context_parts)


# --------------------------------------------------
# 7. Test RAG engine
# --------------------------------------------------

if __name__ == "__main__":

    # Manual indexing only when running this file directly.
    # This does not happen during a live Flask request.

    index_knowledge()

    test_query = (
        "Database connection timeout and connection pool exhausted"
    )

    print("\nTesting retrieval...")
    print("Query:", test_query)

    context = retrieve_context(test_query)

    print("\nRetrieved knowledge:")
    print(context)
