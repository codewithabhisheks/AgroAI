# Kisan AI AgroCare backend

## Architecture

- Flask serves the existing farmer and admin pages and the authenticated `/chat` API.
- MySQL stores users, conversations, reviewed evidence records, uploaded document metadata, and page-aware chunks.
- Gemini generates multilingual answers and embeddings. The API key remains in `backend/.env`; it is never sent to the browser.
- PDFs are parsed with `pypdf`; UTF-8 `.txt` files use the same chunking and embedding pipeline.
- Keyword matching and cosine similarity over Gemini embeddings retrieve evidence. The current implementation ranks up to 5,000 most recently indexed verified chunks per semantic search; tune or replace this for a larger catalogue.

The project does not include a document catalogue. No agricultural sample content is seeded.

## Setup on Windows

From the project root:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set the existing database connection variables, a private `SECRET_KEY`, `GEMINI_API_KEY`, and the configured admin credentials in `backend/.env`. Optionally set `GEMINI_EMBEDDING_MODEL` and `KNOWLEDGE_MIN_SEMANTIC_SIMILARITY` (0 through 1; default 0.55). Never commit `.env` or paste secrets into the browser.

Create the configured MySQL database and tables by importing the project-root `database.sql`, or let the app create the additional AgroCare tables on first use. Existing deployments are migrated for the new source metadata columns when the backend initializes its schema.

Start the backend from `backend`:

```powershell
.venv\Scripts\python.exe app.py
```

The Flask app serves the UI at `http://127.0.0.1:5000`. Sign in as an administrator at `/admin_login.html`, then open **Knowledge Base**.

## Ingesting authorized knowledge

1. Use only a document you are authorized to process. Prefer current, locally applicable official advisories and authoritative ICAR or agricultural-university material.
2. Upload a PDF with selectable text or a UTF-8 `.txt` file (10 MB maximum). Scanned PDFs are rejected; OCR is not configured.
3. Enter source metadata only where it is stated in the publication. A PDF's embedded title and author are used only when available; the publication year, publisher, and URL are not guessed.
4. The backend extracts page text, splits it into overlapping chunks, computes Gemini document embeddings, and stores the original content hash and metadata. Exact duplicate uploads are rejected.
5. New uploads remain **pending and inactive**. Check the original source and evidence before selecting **Verify source**. Only verified documents are searchable by the farmer assistant. Revoking verification removes the document from retrieval; deleting a document removes its chunks too.
6. To add a single short passage instead of uploading a document, use the manual evidence form in the same section. It also remains unverified until reviewed.

Ingestion requires a working Gemini API key and embedding model. If the embedding operation fails, the document is not stored as successfully indexed. Keyword retrieval remains available for individually entered evidence records.

## Diagnose retrieval

The Admin → Knowledge Base page includes **Inspect retrieval**. Enter a farmer question to see its normalized form, detected crop, counts of eligible verified records/documents/chunks/embedded chunks, scored candidate passages, source titles, page numbers, keyword matches, similarity/relevance scores, and the reason no answer would be returned. This diagnostic is admin-only and never generates an answer.

Tomato leaf-yellowing phrasings in English, Kannada, and Telugu are normalized to a crop/symptom search phrase; the original question and selected answer language are still used for response generation. Retrieval combines semantic candidates with keyword candidates, including document chunks that have no embedding. Stored vectors must match the configured 768 dimensions. Citation, source-verification, and numeric-evidence validation remain in force.

The configured local database was inspected during implementation: `verified_agro_knowledge`, `verified_agro_documents`, and `verified_agro_document_chunks` each contained zero rows. Consequently the original question had no evidence to retrieve, independently of the similarity threshold. The live-source integration test is intentionally skipped until an actual authorized tomato/yellowing source is uploaded and verified; it does not seed synthetic agricultural knowledge.

## Testing

From the project root:

```powershell
backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
backend\.venv\Scripts\python.exe -m py_compile backend\app.py backend\tests\test_verified_knowledge.py
```

Most tests use fake database connections and embedding responses. The live tomato evidence test queries the configured MySQL database and skips with the explicit reason if no verified tomato/yellowing source is present; it proves source-cited generation only once such a real source is available. These tests do not prove that live Gemini answer generation works. Test English, Kannada, and Telugu by selecting the language in Plant Doctor before asking a question; a response in another language can be regenerated against verified evidence using the per-answer translation buttons. Keep the original answer visible while comparing translations.

If verified evidence is not found, `/chat` and `/recommend` return the abstention response and an empty evidence list. The crop advisor sends its soil, season, and selected language through the same evidence retrieval pipeline and displays only the grounded answer and its returned sources. No diagnosis confidence score is inferred from an image; image observations are compared with retrieved source text, and image-only identification abstains without supporting evidence. A failed answer-generation request is reported separately from missing evidence.
