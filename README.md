# Assignment 7 - Web Memory Navigator

Chrome extension + FastAPI backend for Session 7 (Memory + RAG).

## What this MVP does

- Auto-indexes newly visited pages (and also supports manual index from popup).
- Searches indexed web memory semantically.
- Opens matched URLs and highlights snippet text.
- Skips confidential pages (expanded domain blocklist).
- Skips noisy search-result pages (Google/Bing/Yahoo/YouTube results).

## Project Structure

- `backend/`
  - `main.py` - FastAPI app (`/api/index`, `/api/search`)
  - `agent.py` - orchestrates the end-to-end agent flow
  - `perception.py` - input cleaning/normalization
  - `memory.py` - memory module wrapper around FAISS store
  - `decision.py` - routing decisions for index/search actions
  - `action.py` - final response generation (Cerebras RAG answer)
  - `memory_store.py` - chunking, embedding, FAISS index, metadata persistence
  - `models.py` - Pydantic request/response models
- `extension/`
  - `manifest.json` - extension config
  - `content.js` - page extraction + highlighting
  - `popup.html/css/js` - UI to index/search memory
  - `background.js` - open-and-highlight flow
- `resources/S7/` - downloaded reference material from Canvas `S7.zip`

## Run Backend

```bash
cd assignment7
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload
```

Check health:

```bash
curl http://localhost:8001/health
```

Check API-key configuration warnings:

```bash
curl http://localhost:8001/config-status
```

## Load Extension

1. Open `chrome://extensions`
2. Enable Developer mode
3. Load unpacked -> select `assignment7/extension`

## Use

1. Open any normal webpage.
2. Browse pages normally (auto-index runs on completed page loads).
3. Optional: click popup -> `Index Current Page` to force re-index current tab.
4. Enter query -> `Search Memory`.
5. Click:
   - `Open` to open source page, or
   - `Open + Highlight` to jump and highlight matched snippet.

## Notes

- Embeddings use OpenRouter when `OPENROUTER_API_KEY` is available.
- Search also generates a concise RAG answer using Cerebras (`CEREBRAS_API_KEY`).
- If OpenRouter is unavailable, backend gracefully falls back to local hash embeddings.
- Open+highlight uses retries to improve reliability on slower page loads.
- FAISS data persists under `backend/data/`.
