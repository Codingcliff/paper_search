const state = {
  topics: [],
  sources: ["all", "arxiv", "pubmed"],
  topicMap: {},
  papers: [],
  stats: {},
  selectedForCompare: new Set(),
  compareResult: null,
  trends: null,
  briefing: null,
  queue: loadQueue(),
};

const els = {
  topicSelect: document.getElementById("topicSelect"),
  sourceSelect: document.getElementById("sourceSelect"),
  queryInput: document.getElementById("queryInput"),
  daysInput: document.getElementById("daysInput"),
  limitInput: document.getElementById("limitInput"),
  loadBtn: document.getElementById("loadBtn"),
  briefBtn: document.getElementById("briefBtn"),
  refreshTrendBtn: document.getElementById("refreshTrendBtn"),
  searchInput: document.getElementById("searchInput"),
  paperFeed: document.getElementById("paperFeed"),
  statCount: document.getElementById("statCount"),
  statWeek: document.getElementById("statWeek"),
  statAge: document.getElementById("statAge"),
  statQueue: document.getElementById("statQueue"),
  trendsTab: document.getElementById("tab-trends"),
  compareTab: document.getElementById("tab-compare"),
  briefingTab: document.getElementById("tab-briefing"),
  queueTab: document.getElementById("tab-queue"),
  paperCardTemplate: document.getElementById("paperCardTemplate"),
};

function loadQueue() {
  try {
    const raw = localStorage.getItem("paperpulse.queue");
    if (!raw) return {};
    return JSON.parse(raw);
  } catch (_) {
    return {};
  }
}

function saveQueue() {
  localStorage.setItem("paperpulse.queue", JSON.stringify(state.queue));
}

function params() {
  return {
    topic: els.topicSelect.value || "ai",
    source: els.sourceSelect.value || "all",
    query: els.queryInput.value.trim(),
    days: Number.parseInt(els.daysInput.value, 10) || 30,
    limit: Number.parseInt(els.limitInput.value, 10) || 40,
  };
}

async function apiGet(path, query = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) q.set(k, String(v));
  const res = await fetch(`${path}?${q.toString()}`);
  if (!res.ok) {
    throw new Error(`${res.status}: ${await res.text()}`);
  }
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}

function short(text, max = 350) {
  if (!text) return "";
  if (text.length <= max) return text;
  return `${text.slice(0, max - 1).trim()}...`;
}

function dateOnly(raw) {
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return raw || "-";
  return d.toISOString().slice(0, 10);
}

function updateStats() {
  els.statCount.textContent = String(state.stats.count ?? state.papers.length);
  els.statWeek.textContent = String(state.stats.within_last_week ?? 0);
  els.statAge.textContent = state.stats.avg_days_old !== null && state.stats.avg_days_old !== undefined ? `${state.stats.avg_days_old} d` : "-";
  els.statQueue.textContent = String(Object.keys(state.queue).length);
}

function renderFeed() {
  const term = els.searchInput.value.trim().toLowerCase();
  const papers = term
    ? state.papers.filter((p) => {
        const text = `${p.title} ${p.summary} ${(p.authors || []).join(" ")}`.toLowerCase();
        return text.includes(term);
      })
    : state.papers;

  els.paperFeed.innerHTML = "";
  if (!papers.length) {
    els.paperFeed.innerHTML = `<p class="empty">No papers to show. Change filters and load again.</p>`;
    return;
  }

  for (const paper of papers) {
    const frag = els.paperCardTemplate.content.cloneNode(true);
    const root = frag.querySelector(".paper-card");
    const title = frag.querySelector(".paper-title");
    const meta = frag.querySelector(".paper-meta");
    const summary = frag.querySelector(".paper-summary");
    const chipRow = frag.querySelector(".chip-row");
    const checkbox = frag.querySelector(".compare-checkbox");
    const queueBtn = frag.querySelector(".queue-btn");
    const absLink = frag.querySelector(".abs-link");
    const pdfLink = frag.querySelector(".pdf-link");

    title.textContent = paper.title;
    const authors = (paper.authors || []).slice(0, 3).join(", ");
    const moreAuthors = (paper.authors || []).length > 3 ? ` +${paper.authors.length - 3}` : "";
    const src = String(paper.source || "unknown").toUpperCase();
    meta.textContent = `${dateOnly(paper.published)} | ${paper.days_old}d old | ${src} | ${authors}${moreAuthors}`;
    summary.textContent = short(paper.summary);

    const chips = [String(paper.source || "").toUpperCase(), paper.primary_category, ...(paper.categories || []).slice(0, 2)].filter(Boolean);
    for (const c of chips) {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = c;
      chipRow.appendChild(chip);
    }

    checkbox.checked = state.selectedForCompare.has(paper.id);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        if (state.selectedForCompare.size >= 6) {
          checkbox.checked = false;
          window.alert("Compare supports up to 6 papers at a time.");
          return;
        }
        state.selectedForCompare.add(paper.id);
      } else {
        state.selectedForCompare.delete(paper.id);
      }
      state.compareResult = null;
      renderCompareTab();
    });

    const inQueue = !!state.queue[paper.id];
    queueBtn.textContent = inQueue ? "Saved" : "Save Queue";
    queueBtn.disabled = inQueue;
    queueBtn.addEventListener("click", () => {
      state.queue[paper.id] = {
        id: paper.id,
        title: paper.title,
        published: paper.published,
        pdf_url: paper.pdf_url,
        abs_url: paper.abs_url,
        source: paper.source || "unknown",
      };
      saveQueue();
      renderQueueTab();
      updateStats();
      queueBtn.textContent = "Saved";
      queueBtn.disabled = true;
    });

    absLink.href = paper.abs_url;
    pdfLink.href = paper.pdf_url;
    absLink.textContent = paper.source === "pubmed" ? "PubMed" : "Abstract";
    pdfLink.textContent = paper.source === "pubmed" ? "Full Text" : "PDF";
    root.style.animationDelay = `${Math.min(9, els.paperFeed.children.length) * 18}ms`;
    els.paperFeed.appendChild(frag);
  }
}

function renderTrends() {
  const tab = els.trendsTab;
  if (!state.trends) {
    tab.innerHTML = `<p class="empty">Load papers then refresh trends.</p>`;
    return;
  }

  const trendRows = (state.trends.top_terms || []).slice(0, 10);
  const maxScore = Math.max(...trendRows.map((r) => r.score), 1);
  const signalHtml = (state.trends.signals || []).map((s) => `<p>• ${s}</p>`).join("");
  const trendHtml = trendRows
    .map((row) => {
      const pct = Math.max(8, Math.round((row.score / maxScore) * 100));
      const momentumPill = row.momentum >= 1.3 ? `<span class="pill up">x${row.momentum} momentum</span>` : `<span class="pill">x${row.momentum}</span>`;
      const supportPill = row.support ? `<span class="pill">${row.support} papers</span>` : "";
      return `
        <div class="trend-row">
          <div class="trend-label">
            <span>${row.term}</span>
            <span>${momentumPill} ${supportPill}</span>
          </div>
          <div class="trend-track"><div class="trend-bar" style="width:${pct}%"></div></div>
        </div>
      `;
    })
    .join("");

  const catHtml = (state.trends.top_categories || [])
    .slice(0, 6)
    .map((c) => `<span class="pill">${c.category}: ${c.count}</span>`)
    .join("");

  const volume = state.trends.daily_volume || [];
  const last7 = volume.slice(-7).map((d) => `${d.date.slice(5)}: ${d.count}`).join(" | ");

  tab.innerHTML = `
    <div class="signal-box">${signalHtml || "<p class='empty'>No signals yet.</p>"}</div>
    <div class="trend-list">${trendHtml || "<p class='empty'>No trend terms found.</p>"}</div>
    <div class="signal-box"><p><strong>Category spread</strong></p><p>${catHtml || "<span class='muted'>No category data.</span>"}</p></div>
    <div class="signal-box"><p><strong>Daily volume (last 7 points)</strong></p><p class="muted">${last7 || "No timeline data."}</p></div>
  `;
}

function renderBriefing() {
  const tab = els.briefingTab;
  if (!state.briefing) {
    tab.innerHTML = `<p class="empty">Generate briefing to see what matters now.</p>`;
    return;
  }

  const must = (state.briefing.must_reads || [])
    .map(
      (p) => `
      <div class="brief-box">
        <p><strong>${p.title}</strong></p>
        <p class="muted">${dateOnly(p.published)}</p>
        <p>${p.why_it_matters}</p>
        <p><a href="${p.pdf_url}" target="_blank" rel="noopener noreferrer">Open PDF</a></p>
      </div>
    `,
    )
    .join("");

  const themes = (state.briefing.themes || []).map((x) => `<p>• ${x}</p>`).join("");
  const blind = (state.briefing.blind_spots || []).map((x) => `<p class="danger">• ${x}</p>`).join("");

  tab.innerHTML = `
    <div class="brief-box">
      <p><strong>Headline</strong></p>
      <p>${state.briefing.headline || "No headline."}</p>
    </div>
    ${must || "<p class='empty'>No must-read items.</p>"}
    <div class="brief-box"><p><strong>Themes</strong></p>${themes || "<p class='muted'>No themes.</p>"}</div>
    <div class="brief-box"><p><strong>Blind Spots</strong></p>${blind || "<p class='muted'>No gaps identified.</p>"}</div>
  `;
}

function renderCompareTab() {
  const tab = els.compareTab;
  const selected = state.papers.filter((p) => state.selectedForCompare.has(p.id));
  const header = `
    <div class="compare-box">
      <p><strong>${selected.length}</strong> selected (max 6).</p>
      <button id="runCompareBtn" class="btn btn-secondary btn-tiny">Run Compare</button>
      <button id="clearCompareBtn" class="btn btn-tiny ghost">Clear</button>
    </div>
  `;

  let body = "";
  if (selected.length < 2) {
    body = `<p class="empty">Select at least 2 papers in the feed, then run compare.</p>`;
  } else if (!state.compareResult) {
    body = `<p class="empty">Ready to compare selected papers.</p>`;
  } else {
    const rows = (state.compareResult.rows || [])
      .map(
        (r) => `
        <tr>
          <td>${r.title}</td>
          <td>${r.contribution}</td>
          <td>${r.evidence}</td>
          <td>${r.risk_or_gap}</td>
        </tr>
      `,
      )
      .join("");
    const shared = (state.compareResult.shared_terms || []).map((t) => `<span class="pill hot">${t}</span>`).join("");
    body = `
      <div class="compare-box"><p><strong>Shared concepts</strong></p><p>${shared || "<span class='muted'>No strong overlap terms.</span>"}</p></div>
      <table class="table">
        <thead>
          <tr><th>Paper</th><th>Contribution</th><th>Evidence</th><th>Risk / Gap</th></tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  tab.innerHTML = `${header}${body}`;
  const runBtn = document.getElementById("runCompareBtn");
  const clearBtn = document.getElementById("clearCompareBtn");
  if (runBtn) {
    runBtn.addEventListener("click", async () => {
      try {
        const payload = { papers: selected.slice(0, 6) };
        state.compareResult = await apiPost("/api/compare", payload);
        renderCompareTab();
      } catch (err) {
        window.alert(`Compare failed: ${err.message}`);
      }
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      state.selectedForCompare.clear();
      state.compareResult = null;
      renderFeed();
      renderCompareTab();
    });
  }
}

function renderQueueTab() {
  const tab = els.queueTab;
  const items = Object.values(state.queue);
  if (!items.length) {
    tab.innerHTML = `<p class="empty">Queue is empty. Save papers from the feed.</p>`;
    return;
  }
  const rows = items
    .map((item) => {
      const absLabel = item.source === "pubmed" ? "PubMed" : "Abstract";
      const fullTextLabel = item.source === "pubmed" ? "Full Text" : "PDF";
      return `
      <div class="queue-box">
        <p><strong>${item.title}</strong></p>
        <p class="muted">${dateOnly(item.published)} | ${String(item.source || "unknown").toUpperCase()}</p>
        <p>
          <a href="${item.abs_url}" target="_blank" rel="noopener noreferrer">${absLabel}</a> |
          <a href="${item.pdf_url}" target="_blank" rel="noopener noreferrer">${fullTextLabel}</a>
        </p>
        <button data-remove="${item.id}" class="btn btn-tiny ghost">Remove</button>
      </div>
    `;
    })
    .join("");

  tab.innerHTML = `
    <div class="queue-box">
      <p><strong>${items.length} items</strong></p>
      <button id="exportQueueBtn" class="btn btn-secondary btn-tiny">Export Markdown</button>
    </div>
    ${rows}
  `;

  tab.querySelectorAll("[data-remove]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-remove");
      delete state.queue[id];
      saveQueue();
      renderQueueTab();
      renderFeed();
      updateStats();
    });
  });

  const exportBtn = document.getElementById("exportQueueBtn");
  if (exportBtn) {
    exportBtn.addEventListener("click", () => {
      const md = [
        "# PaperPulse Reading Queue",
        "",
        ...items.map((i, idx) => `${idx + 1}. [${i.title}](${i.abs_url})`),
      ].join("\n");
      const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "paperpulse-queue.md";
      a.click();
      URL.revokeObjectURL(url);
    });
  }
}

async function loadTopics() {
  const data = await apiGet("/api/topics");
  state.topics = data.topics || [];
  state.sources = data.sources || state.sources;
  state.topicMap = Object.fromEntries(state.topics.map((topic) => [topic.key, topic]));

  els.topicSelect.innerHTML = state.topics
    .map((t) => `<option value="${t.key}">${t.label}</option>`)
    .join("");
  els.sourceSelect.innerHTML = state.sources
    .map((source) => `<option value="${source}">${source === "all" ? "All" : source === "arxiv" ? "arXiv" : "PubMed"}</option>`)
    .join("");

  els.topicSelect.value = "ai";
  els.sourceSelect.value = "all";
}

function applyTopicDefaults() {
  const topic = state.topicMap[els.topicSelect.value];
  if (!topic) return;
  if (topic.preferred_source) {
    els.sourceSelect.value = topic.preferred_source;
  }

  if (!els.queryInput.value.trim()) {
    if (topic.preferred_source === "pubmed") {
      els.queryInput.placeholder = "e.g., SF3B1 mutation, splice-switching, neoantigen";
    } else {
      els.queryInput.placeholder = "e.g., world model, 3D Gaussian, reasoning";
    }
  }
}

async function loadPapers() {
  const p = params();
  const data = await apiGet("/api/papers", p);
  state.papers = data.papers || [];
  state.stats = data.stats || {};

  const availableIds = new Set(state.papers.map((x) => x.id));
  state.selectedForCompare = new Set([...state.selectedForCompare].filter((id) => availableIds.has(id)));
}

async function refreshTrends() {
  const p = params();
  state.trends = await apiGet("/api/trends", { ...p, limit: Math.max(p.limit, 70) });
}

async function refreshBriefing() {
  const p = params();
  state.briefing = await apiGet("/api/briefing", { ...p, limit: Math.min(Math.max(p.limit, 20), 60) });
}

function setLoading(btn, loadingLabel) {
  const original = btn.textContent;
  btn.disabled = true;
  btn.textContent = loadingLabel;
  return () => {
    btn.disabled = false;
    btn.textContent = original;
  };
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-content").forEach((content) => {
    content.classList.toggle("active", content.id === `tab-${tabName}`);
  });
}

function bindEvents() {
  els.loadBtn.addEventListener("click", async () => {
    const done = setLoading(els.loadBtn, "Loading...");
    try {
      await loadPapers();
      renderFeed();
      updateStats();
      renderCompareTab();
      renderQueueTab();
      await refreshTrends();
      renderTrends();
    } catch (err) {
      window.alert(`Load failed: ${err.message}`);
    } finally {
      done();
    }
  });

  els.refreshTrendBtn.addEventListener("click", async () => {
    const done = setLoading(els.refreshTrendBtn, "Crunching...");
    try {
      await refreshTrends();
      renderTrends();
      switchTab("trends");
    } catch (err) {
      window.alert(`Trend refresh failed: ${err.message}`);
    } finally {
      done();
    }
  });

  els.briefBtn.addEventListener("click", async () => {
    const done = setLoading(els.briefBtn, "Briefing...");
    try {
      await refreshBriefing();
      renderBriefing();
      switchTab("briefing");
    } catch (err) {
      window.alert(`Briefing failed: ${err.message}`);
    } finally {
      done();
    }
  });

  els.searchInput.addEventListener("input", () => renderFeed());
  els.topicSelect.addEventListener("change", () => applyTopicDefaults());
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
}

async function boot() {
  renderTrends();
  renderCompareTab();
  renderBriefing();
  renderQueueTab();
  updateStats();
  bindEvents();
  await loadTopics();
  applyTopicDefaults();
  await loadPapers();
  renderFeed();
  updateStats();
  renderCompareTab();
  await refreshTrends();
  renderTrends();
}

boot().catch((err) => {
  els.paperFeed.innerHTML = `<p class="empty danger">Startup failed: ${err.message}</p>`;
});
