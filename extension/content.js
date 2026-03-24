const CONFIDENTIAL_PATTERNS = [
  "mail.google.com",
  "web.whatsapp.com",
  "outlook.office.com",
  "drive.google.com",
  "docs.google.com",
  "bank",
  "netbanking",
  "paytm.com",
  "phonepe.com",
  "paypal.com",
];

const NOISY_PAGE_RULES = [
  {
    hostIncludes: "google.com",
    pathEquals: "/",
    reason: "Search portal page skipped",
  },
  {
    hostIncludes: "www.google.com",
    pathEquals: "/",
    reason: "Search portal page skipped",
  },
  {
    hostIncludes: "google.",
    pathEquals: "/search",
    reason: "Search engine results page skipped",
  },
  {
    hostIncludes: "bing.com",
    pathEquals: "/search",
    reason: "Search engine results page skipped",
  },
  {
    hostIncludes: "search.yahoo.com",
    reason: "Search engine results page skipped",
  },
  {
    hostIncludes: "youtube.com",
    pathEquals: "/",
    reason: "Video portal homepage skipped",
  },
  {
    hostIncludes: "youtube.com",
    pathEquals: "/results",
    reason: "Search results page skipped",
  },
  {
    hostIncludes: "youtube.com",
    pathEquals: "/feed/subscriptions",
    reason: "Subscription feed page skipped",
  },
];

function isConfidentialPage(url) {
  return CONFIDENTIAL_PATTERNS.some((p) => url.includes(p));
}

function getNoisyPageReason(url) {
  try {
    const u = new URL(url);
    const host = u.hostname.toLowerCase();
    const path = u.pathname.toLowerCase();
    for (const rule of NOISY_PAGE_RULES) {
      if (rule.hostIncludes && !host.includes(rule.hostIncludes)) continue;
      if (rule.pathEquals && path !== rule.pathEquals) continue;
      return rule.reason || "Noisy page skipped";
    }
    return null;
  } catch {
    return null;
  }
}

function extractPageText() {
  const title = document.title || "";
  const url = window.location.href;
  const text = (document.body?.innerText || "").replace(/\s+/g, " ").trim();
  return { title, url, content: text };
}

function clearHighlights() {
  document.querySelectorAll("mark.__a7_highlight").forEach((el) => {
    const parent = el.parentNode;
    if (!parent) return;
    parent.replaceChild(document.createTextNode(el.textContent || ""), el);
    parent.normalize();
  });
}

function highlightSnippet(snippet) {
  if (!snippet) return false;
  clearHighlights();
  const needle = snippet.replace(/\s+/g, " ").trim().slice(0, 180);
  if (!needle) return false;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const normalizedNeedle = needle.toLowerCase();
  const fallbackTokens = normalizedNeedle.split(" ").filter((t) => t.length >= 4).slice(0, 6);
  let node;
  while ((node = walker.nextNode())) {
    const text = (node.nodeValue || "").replace(/\s+/g, " ");
    const lowered = text.toLowerCase();

    // First try exact-ish phrase match.
    let idx = lowered.indexOf(normalizedNeedle);
    let hitLength = needle.length;

    // If phrase not found, fallback to token overlap.
    if (idx < 0 && fallbackTokens.length) {
      for (const token of fallbackTokens) {
        const tIdx = lowered.indexOf(token);
        if (tIdx >= 0) {
          idx = tIdx;
          hitLength = Math.min(120, text.length - tIdx);
          break;
        }
      }
    }

    if (idx >= 0) {
      const before = text.slice(0, idx);
      const hit = text.slice(idx, idx + hitLength);
      const after = text.slice(idx + hitLength);
      const mark = document.createElement("mark");
      mark.className = "__a7_highlight";
      mark.style.background = "#fde68a";
      mark.style.padding = "0 2px";
      mark.textContent = hit;
      const frag = document.createDocumentFragment();
      if (before) frag.appendChild(document.createTextNode(before));
      frag.appendChild(mark);
      if (after) frag.appendChild(document.createTextNode(after));
      node.parentNode.replaceChild(frag, node);
      mark.scrollIntoView({ behavior: "smooth", block: "center" });
      return true;
    }
  }
  return false;
}

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "extractPageData") {
    const data = extractPageText();
    if (isConfidentialPage(data.url)) {
      const host = new URL(data.url).hostname;
      sendResponse({ skipped: true, reason: `Confidential site blocked: ${host}` });
      return;
    }
    const noisyReason = getNoisyPageReason(data.url);
    if (noisyReason) {
      sendResponse({ skipped: true, reason: noisyReason });
      return;
    }
    sendResponse({ skipped: false, ...data });
    return;
  }

  if (request.action === "highlightSnippet") {
    const ok = highlightSnippet(request.snippet || "");
    sendResponse({ success: ok });
    return;
  }
});
