const API_BASE = "http://localhost:8001";
const lastIndexedByTab = new Map();

function isSpecialPage(url) {
  return !url || url.startsWith("chrome://") || url.startsWith("chrome-extension://");
}

function autoIndexTab(tabId, url) {
  if (!tabId || isSpecialPage(url)) return;

  const lastUrl = lastIndexedByTab.get(tabId);
  if (lastUrl === url) return;
  lastIndexedByTab.set(tabId, url);

  chrome.tabs.sendMessage(tabId, { action: "extractPageData" }, async (resp) => {
    if (chrome.runtime.lastError || !resp || resp.skipped) return;
    try {
      await fetch(`${API_BASE}/api/index`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: resp.url,
          title: resp.title,
          content: resp.content,
        }),
      });
    } catch {
      // Silent fail: auto-index should not disturb user navigation flow.
    }
  });
}

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status !== "complete") return;
  autoIndexTab(tabId, tab?.url || "");
});

chrome.tabs.onRemoved.addListener((tabId) => {
  lastIndexedByTab.delete(tabId);
});

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action !== "openAndHighlight") return;

  const { url, snippet } = request;
  const tryHighlight = (tabId, retriesLeft = 8) => {
    chrome.tabs.sendMessage(tabId, { action: "highlightSnippet", snippet }, (resp) => {
      if (resp?.success) {
        sendResponse({ success: true });
        return;
      }
      if (retriesLeft <= 0) {
        sendResponse({ success: false, message: "Could not highlight snippet." });
        return;
      }
      setTimeout(() => tryHighlight(tabId, retriesLeft - 1), 450);
    });
  };

  chrome.tabs.create({ url }, (tab) => {
    if (!tab || !tab.id) {
      sendResponse({ success: false });
      return;
    }

    const tabId = tab.id;
    const listener = (updatedTabId, info) => {
      if (updatedTabId !== tabId || info.status !== "complete") return;
      chrome.tabs.onUpdated.removeListener(listener);
      tryHighlight(tabId);
    };
    chrome.tabs.onUpdated.addListener(listener);
  });
  return true;
});
