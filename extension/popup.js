const API_BASE = "http://localhost:8001";

const indexBtn = document.getElementById("indexBtn");
const searchBtn = document.getElementById("searchBtn");
const indexStatus = document.getElementById("indexStatus");
const searchStatus = document.getElementById("searchStatus");
const providerStatus = document.getElementById("providerStatus");
const answerBox = document.getElementById("answerBox");
const queryInput = document.getElementById("queryInput");
const resultsEl = document.getElementById("results");

async function getActiveTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  return tabs[0] || null;
}

async function indexCurrentPage() {
  indexStatus.textContent = "Indexing...";
  const tab = await getActiveTab();
  if (!tab?.id) {
    indexStatus.textContent = "No active tab.";
    return;
  }

  chrome.tabs.sendMessage(tab.id, { action: "extractPageData" }, async (resp) => {
    if (chrome.runtime.lastError || !resp) {
      indexStatus.textContent = "Cannot access page content.";
      return;
    }
    if (resp.skipped) {
      indexStatus.textContent = `Skipped: ${resp.reason}`;
      return;
    }
    try {
      const r = await fetch(`${API_BASE}/api/index`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: resp.url,
          title: resp.title,
          content: resp.content,
        }),
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Index failed");
      indexStatus.textContent = `Indexed ${data.chunks_added} chunks.`;
    } catch (e) {
      indexStatus.textContent = `Index error: ${e.message}`;
    }
  });
}

function renderResults(results) {
  resultsEl.innerHTML = "";
  if (!results.length) {
    resultsEl.innerHTML = "<div class='status'>No results found.</div>";
    return;
  }
  for (const item of results) {
    const div = document.createElement("div");
    div.className = "result";
    div.innerHTML = `
      <h4>${item.title || item.url}</h4>
      <p>${item.snippet}</p>
      <div class="actions">
        <button class="small-btn open-btn">Open</button>
        <button class="small-btn hl-btn">Open + Highlight</button>
      </div>
    `;
    div.querySelector(".open-btn").addEventListener("click", () => {
      chrome.tabs.create({ url: item.url });
    });
    div.querySelector(".hl-btn").addEventListener("click", () => {
      chrome.runtime.sendMessage({
        action: "openAndHighlight",
        url: item.url,
        snippet: item.snippet,
      }, (resp) => {
        if (resp?.success) {
          searchStatus.textContent = "Opened page and highlighted best match.";
        } else {
          searchStatus.textContent = resp?.message || "Opened page, but highlight was not found.";
        }
      });
    });
    resultsEl.appendChild(div);
  }
}

async function searchMemory() {
  const query = queryInput.value.trim();
  if (!query) {
    searchStatus.textContent = "Enter a query.";
    return;
  }
  searchStatus.textContent = "Searching...";
  try {
    const r = await fetch(`${API_BASE}/api/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, top_k: 5 }),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail || "Search failed");
    searchStatus.textContent = `Found ${data.results.length} result(s).`;
    providerStatus.textContent = `Embedding provider: ${data.embedding_provider || "unknown"}`;
    answerBox.textContent = data.answer ? `RAG answer:\n${data.answer}` : "";
    renderResults(data.results);
  } catch (e) {
    searchStatus.textContent = `Search error: ${e.message}`;
  }
}

indexBtn.addEventListener("click", indexCurrentPage);
searchBtn.addEventListener("click", searchMemory);
