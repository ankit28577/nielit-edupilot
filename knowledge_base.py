
import sqlite3
import json
import numpy as np
import fitz

from pathlib import Path
from google import genai


DB_PATH = Path("database/edupilot.db")
EMBEDDING_MODEL = "gemini-embedding-001"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            page_number INTEGER NOT NULL,
            content TEXT NOT NULL,
            embedding TEXT NOT NULL
        )
    """)

    connection.commit()
    return connection


def split_text(text, chunk_size=900, overlap=150):

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def create_embeddings(texts, api_key, task_type):

    client = genai.Client(api_key=api_key)

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config={
            "task_type": task_type,
            "output_dimensionality": 768
        }
    )

    return [
        embedding.values
        for embedding in response.embeddings
    ]


def index_pdf(pdf_bytes, filename, api_key):

    document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    all_chunks = []
    page_numbers = []

    for page_index, page in enumerate(document):

        page_text = page.get_text("text")

        if not page_text.strip():
            continue

        chunks = split_text(page_text)

        for chunk in chunks:
            all_chunks.append(chunk)
            page_numbers.append(page_index + 1)

    document.close()

    if not all_chunks:
        raise ValueError(
            "No readable text found in this PDF. "
            "It may be a scanned document."
        )

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM document_chunks WHERE filename = ?",
        (filename,)
    )

    try:

        for start in range(0, len(all_chunks), 20):

            batch_texts = all_chunks[start:start + 20]

            embeddings = create_embeddings(
                batch_texts,
                api_key,
                "RETRIEVAL_DOCUMENT"
            )

            for i, embedding in enumerate(embeddings):

                actual_index = start + i

                cursor.execute("""
                    INSERT INTO document_chunks
                    (filename, page_number, content, embedding)
                    VALUES (?, ?, ?, ?)
                """, (
                    filename,
                    page_numbers[actual_index],
                    batch_texts[i],
                    json.dumps(embedding)
                ))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return len(all_chunks)


def search_knowledge(query, api_key, top_k=5):

    query_embedding = create_embeddings(
        [query],
        api_key,
        "RETRIEVAL_QUERY"
    )[0]

    query_vector = np.array(
        query_embedding,
        dtype=np.float32
    )

    connection = get_connection()

    rows = connection.execute("""
        SELECT filename, page_number, content, embedding
        FROM document_chunks
    """).fetchall()

    connection.close()

    results = []

    for filename, page, content, embedding in rows:

        document_vector = np.array(
            json.loads(embedding),
            dtype=np.float32
        )

        denominator = (
            np.linalg.norm(query_vector)
            * np.linalg.norm(document_vector)
        )

        if denominator == 0:
            continue

        similarity = float(
            np.dot(query_vector, document_vector)
            / denominator
        )

        results.append({
            "filename": filename,
            "page": page,
            "content": content,
            "score": similarity
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]

