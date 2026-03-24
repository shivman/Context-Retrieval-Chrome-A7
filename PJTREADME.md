# Session 7 Project Guide (Memory + RAG)

This file explains what to build for Assignment 7 and how to execute it step-by-step.

## Project Goal

Build a browser-based memory assistant that:
- captures web page content (except sensitive sites),
- converts content to embeddings,
- stores/retrieves context with a FAISS index,
- lets the user search memory and opens/highlights the matched page content.

## Expected Outcome

By the end, your project should:
- keep long-term memory of visited page content,
- answer/search from indexed web history semantically (not keyword-only),
- navigate back to the source page and highlight relevant text/snippet.

## Assignment 7 Requirements (Practical)

1. Chrome extension monitors pages you visit.
2. Skip confidential websites (for example: Gmail, WhatsApp, banking).
3. Generate embeddings for page chunks (nomic or any suitable model).
4. Build and use a FAISS index mapped to URLs/chunks.
5. Provide search in extension UI.
6. Open matched URL and highlight the relevant content.
7. Submit GitHub repo + YouTube demo.

## Current Folder Structure

- `resources/S7.zip`: downloaded reference package from Canvas
- `resources/S7/`: extracted starter files and examples
  - `agent.py`, `memory.py`, `decision.py`, `action.py`, `perception.py`
  - `faiss_index/` sample index artifacts
  - `documents/` sample source docs

## Suggested Implementation Plan

### Phase 1: Core pipeline
- Ingestion: pull page text from active tab.
- Chunking: split content into manageable chunks.
- Embeddings: encode chunks into vectors.
- Storage: upsert vectors + metadata (`url`, `title`, `chunk_id`, snippet).

### Phase 2: Retrieval
- Search query -> embedding -> top-k FAISS matches.
- Return ranked results with confidence score + snippet.
- Show results in extension popup.

### Phase 3: Navigation and highlight
- On result click: open/focus original URL.
- Inject content script to find/scroll/highlight snippet text.
- Handle fallback if exact text not found.

### Phase 4: Safety and UX
- Blocklist sensitive domains.
- Add clear status messages (`indexed`, `skipped`, `error`).
- Provide controls: reindex current page, clear memory, export/import index.

## Tech Notes

- Keep secrets in root `.env` only.
- Do not commit tokens or local secrets.
- Use one shared Conda environment (no assignment-specific `.venv`).

## How to Use the Downloaded S7 Material

Use `resources/S7/` as reference and starter logic:
- reuse memory and retrieval flow design,
- adapt it for browser page ingestion use case,
- keep your final code organized under `assignment7/` project files.

## Suggested Deliverables

- Working extension (capture + search + highlight)
- FAISS memory pipeline implementation
- README with setup and usage
- Demo video covering:
  - indexing a page
  - semantic search
  - open-and-highlight behavior
  - confidential-site skip logic

## Next Step

Create project source folders under `assignment7/` (for example `extension/`, `backend/`, `scripts/`) and start with indexing one page end-to-end before adding advanced features.
