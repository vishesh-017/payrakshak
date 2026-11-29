/* PAYRAKHSHAK Frontend Workspace */

const ADMIN_VIEWS = [
  { id: "overview", label: "Overview", title: "Intelligence Overview", kicker: "Analyst Command Center", icon: "grid" },
  { id: "complaints", label: "Complaints", title: "Complaint Intake & Corpus", kicker: "Analyst Command Center", icon: "file" },
  { id: "campaigns", label: "Campaigns", title: "Fraud Campaign Waves", kicker: "Analyst Command Center", icon: "layers" },
  { id: "network", label: "Fraud Graph", title: "Cross-Campaign Fraud Graph", kicker: "Network Intelligence", icon: "graph" },
  { id: "lookup", label: "Identifier Lookup", title: "Identifier Threat Lookup", kicker: "Forensic Registry", icon: "search" },
  { id: "reports", label: "Verification", title: "Verification Queue", kicker: "Case Triage", icon: "shield" },
  { id: "victim", label: "Victim Desk", title: "Victim Assistance Desk", kicker: "1930 Recovery Ops", icon: "heart" },
];

const USER_VIEWS = [
  { id: "overview", label: "Safety Overview", title: "Citizen Safety Hub", kicker: "Citizen Protection Desk", icon: "grid" },
  { id: "complaints", label: "My Complaints", title: "File & Track Complaints", kicker: "Citizen Protection Desk", icon: "file" },
  { id: "campaigns", label: "Scam Advisories", title: "Active Scam Advisories", kicker: "Public Threat Radar", icon: "layers" },
  { id: "lookup", label: "Scam Checker", title: "Check UPI, Phone or Link", kicker: "Pre-Payment Verification", icon: "search" },
  { id: "victim", label: "Victim Helpdesk", title: "1930 Victim Helpdesk", kicker: "Guided Financial Recovery", icon: "heart" },
];

const ICONS = {
  grid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/></svg>',
  file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
  layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
  graph: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="6" cy="6" r="3"/><circle cx="18" cy="6" r="3"/><circle cx="12" cy="18" r="3"/><line x1="8.6" y1="7.5" x2="15.4" y2="7.5"/><line x1="7.4" y1="8.7" x2="10.7" y2="15.3"/><line x1="16.6" y1="8.7" x2="13.3" y2="15.3"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
  shield: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>',
  heart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.58 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
};

const SAMPLES = {
  kyc_en: "A caller on +91-9811100001 claiming to be bank support told me my KYC had expired. I opened SBI KYC Verify and shared the OTP. Rs 14,500 moved immediately to kycdesk.help@ybl via https://sbi-kyc-help.example/update.",
  loan_hi: "घर पर कॉल आया कि लोन तभी मंजूर होगा जब प्रोसेसिंग फीस पहले भेजूंगा। मैंने 8500 रुपये UPI loanfee.proc@okaxis पर ट्रांसफर कर दिए। कॉल नंबर 9822200003 था।",
  invest_mix: "Stock Profit Pro trading group promised daily profit. स्क्रीन पर मुनाफा दिखाकर और इन्वेस्टमेंट मांगी। Rs 21,000 transferred to tradeprofit.pay@ibl from caller 9833300004 via https://stock-profit-pro.example/join.",
  delivery_en: "Courier SMS from Amazon Delivery Failed warned the parcel would return unless I paid Rs 3,400 to refund.desk@ybl. Caller used 9844400005 and link https://amz-delivery-update.example/track.",
};

const auth = {
  token: localStorage.getItem("payrakh_token") || "",
  user: JSON.parse(localStorage.getItem("payrakh_user") || "null"),
};

const state = {
  overview: null,
  complaints: [],
  campaigns: [],
  graph: { nodes: [], edges: [] },
  reports: [],
};

const ui = {
  view: "overview",
  network: null,
  graphSearch: "",
  graphZoom: 1,
  filterCampaign: "",
  filterRisk: "",
  filterLang: "",
  complaintSearch: "",
  complaintSort: "newest",
  campaignStage: "",
  reportFilter: "all",
};

const svgNS = "http://www.w3.org/2000/svg";
let toastTimer = null;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

function api(path, options = {}) {
  const headers = { "content-type": "application/json", ...(options.headers || {}) };
  if (auth.token) headers.authorization = `Bearer ${auth.token}`;
  return fetch((window.PAYRAKH_API || "") + path, {
    ...options,
    headers,
  }).then(async (response) => {
    const data = await response.json().catch(() => ({}));
    if (response.status === 401 && auth.token && !path.startsWith("/api/auth/")) {
      clearSession();
      renderAuthGate("Your session expired. Please sign in again.");
      throw new Error(data.error || "Session expired.");
    }
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
  });
}

function setStatus(message, isError = false) {
  const el = document.getElementById("status");
  if (!message) {
    el.hidden = true;
    el.textContent = "";
    el.classList.remove("error");
    return;
  }
  el.textContent = message;
  el.classList.toggle("error", Boolean(isError));
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 5000);
}

function saveSession(token, user) {
  auth.token = token;
  auth.user = user;
  localStorage.setItem("payrakh_token", token);
  localStorage.setItem("payrakh_user", JSON.stringify(user));
}

function clearSession() {
  auth.token = "";
  auth.user = null;
  localStorage.removeItem("payrakh_token");
  localStorage.removeItem("payrakh_user");
}

function isAdmin() {
  return auth.user?.role === "admin";
}

function allowedViews() {
  return isAdmin() ? ADMIN_VIEWS : USER_VIEWS;
}

function pill(band, text) {
  return `<span class="pill ${esc(band)}">${esc(text || band)}</span>`;
}

function langLabel(lang) {
  return { en: "English", hi: "हिंदी (Hindi)", mixed: "Mixed / Hinglish" }[lang] || lang;
}

function kindLabel(kind) {
  return { upi: "UPI ID", phone: "Mobile", url: "Website", app: "App" }[kind] || kind;
}

function formatInr(amount) {
  if (!amount) return "—";
  return `₹${Number(amount).toLocaleString("en-IN")}`;
}

/* Format raw complaint text with inline clickable highlights for UPI, phones, URLs, apps & amounts */
function formatComplaintText(text, interactive = true) {
  const raw = String(text || "");
  const patterns = [
    { type: "upi", regex: /\b[a-z0-9][a-z0-9.\-_]{1,40}@(?:ybl|paytm|okaxis|okhdfcbank|oksbi|okicici|ibl|axl|apl|upi)\b/gi },
    { type: "url", regex: /(?:https?:\/\/|www\.)[^\s<>"')]+/gi },
    { type: "phone", regex: /(?:\+91[\s\-]?|0)?[6-9]\d{9}\b/g },
    { type: "amt", regex: /(?:₹|rs\.?|inr)\s*\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s*(?:रुपये|रुपए)/gi },
    { type: "app", regex: /\b(?:SBI|HDFC|ICICI|Easy|Stock|Amazon|Flipkart)\s+(?:KYC|Loan|Profit|Delivery)\s+(?:Verify|Update|Approval|Pro|Failed)\b/gi },
  ];

  const matches = [];
  for (const { type, regex } of patterns) {
    regex.lastIndex = 0;
    let m;
    while ((m = regex.exec(raw)) !== null) {
      let val = m[0];
      if (type === "url") val = val.replace(/[.,;>\])}]+$/, "");
      matches.push({ start: m.index, end: m.index + val.length, text: val, type });
    }
  }
  matches.sort((a, b) => a.start - b.start || (b.end - b.start) - (a.end - a.start));

  const clean = [];
  let cursor = 0;
  for (const m of matches) {
    if (m.start < cursor) continue;
    clean.push(m);
    cursor = m.end;
  }

  let html = "";
  let pos = 0;
  for (const m of clean) {
    if (m.start > pos) html += esc(raw.slice(pos, m.start));
    const lookupAttr = interactive && m.type !== "amt" ? ` data-lookup="${esc(m.text)}" title="Click to look up ${esc(m.text)}"` : "";
    html += `<mark class="ent-mark ent-${m.type}"${lookupAttr}>${esc(m.text)}</mark>`;
    pos = m.end;
  }
  if (pos < raw.length) html += esc(raw.slice(pos));
  return html;
}

/* Format step guidance cleanly with highlighted 1930 helpline and clickable cybercrime.gov.in */
function formatStepDetail(text) {
  let out = esc(text || "");
  out = out.replace(
    /https:\/\/cybercrime\.gov\.in/g,
    '<a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" class="step-link">https://cybercrime.gov.in ↗</a>'
  );
  out = out.replace(/\b1930\b/g, '<span class="helpline-tag">1930</span>');
  return out;
}

/* Live client-side entity extraction preview while typing */
function extractPreview(text) {
  const upis = [...new Set((text.match(/\b[a-z0-9][a-z0-9.\-_]{1,40}@(?:ybl|paytm|okaxis|okhdfcbank|oksbi|okicici|ibl|axl|apl|upi)\b/gi) || []).map((v) => v.toLowerCase()))];
  const phones = [...new Set((text.match(/(?:\+91[\s\-]?|0)?([6-9]\d{9})\b/g) || []).map((v) => v.replace(/\D/g, "").slice(-10)))];
  const urls = [...new Set((text.match(/(?:https?:\/\/|www\.)[^\s<>"')]+/gi) || []).map((v) => v.replace(/[.,;>\])}]+$/, "")))];
  const apps = [...new Set(text.match(/\b(?:SBI|HDFC|ICICI|Easy|Stock|Amazon|Flipkart)\s+(?:KYC|Loan|Profit|Delivery)\s+(?:Verify|Update|Approval|Pro|Failed)\b/gi) || [])];
  const dev = (text.match(/[\u0900-\u097F]/g) || []).length;
  const lat = (text.match(/[A-Za-z]/g) || []).length;
  const lang = dev >= 12 && lat >= 24 ? "Mixed / Hinglish" : dev >= 12 ? "हिंदी (Hindi)" : "English";
  return { upis, phones, urls, apps, lang };
}

function updateLivePreview() {
  const textarea = document.getElementById("complaint-text");
  const countEl = document.getElementById("char-count");
  const previewEl = document.getElementById("live-extract-preview");
  if (!textarea || !countEl || !previewEl) return;
  const text = textarea.value;
  countEl.textContent = `${text.length} / 4000`;
  if (text.trim().length < 6) {
    previewEl.hidden = true;
    return;
  }
  const ex = extractPreview(text);
  const badges = [];
  badges.push(`<span class="lang-pill">${esc(ex.lang)}</span>`);
  for (const u of ex.upis) badges.push(`<span class="ent-mark ent-upi">${esc(u)}</span>`);
  for (const p of ex.phones) badges.push(`<span class="ent-mark ent-phone">${esc(p)}</span>`);
  for (const url of ex.urls) badges.push(`<span class="ent-mark ent-url">${esc(url)}</span>`);
  for (const app of ex.apps) badges.push(`<span class="ent-mark ent-app">${esc(app)}</span>`);
  previewEl.innerHTML = `<strong>Live Extraction Preview:</strong> ${badges.join(" ")}`;
  previewEl.hidden = false;
}

/* ==================== DATA REFRESH & RENDERING ==================== */
async function refresh() {
  if (!auth.user) return;
  const requests = [
    api("/api/overview"),
    api("/api/complaints"),
    api("/api/campaigns"),
    api("/api/reports"),
    isAdmin() ? api("/api/graph") : Promise.resolve({ nodes: [], edges: [] }),
  ];
  const [overview, complaints, campaigns, reports, graph] = await Promise.all(requests);
  state.overview = overview;
  state.complaints = complaints.complaints || [];
  state.campaigns = campaigns.campaigns || [];
  state.reports = reports.reports || [];
  state.graph = graph || { nodes: [], edges: [] };
}

function renderChrome() {
  const user = auth.user;
  if (!user) return;
  document.getElementById("auth-gate").hidden = true;
  document.getElementById("app-shell").hidden = false;

  const initials = user.name.split(/\s+/).slice(0, 2).map((w) => w[0]?.toUpperCase() || "").join("") || "U";
  document.getElementById("user-avatar").textContent = initials;
  document.getElementById("user-name").textContent = user.name;
  document.getElementById("user-title").textContent = user.title || (isAdmin() ? "Fraud Analyst" : "Citizen Portal");

  const badge = document.getElementById("user-role-badge");
  badge.textContent = isAdmin() ? "ADMIN" : "USER";
  badge.className = `role-badge ${isAdmin() ? "role-admin" : "role-user"}`;

  document.getElementById("switch-role-btn").textContent = isAdmin() ? "Switch to User" : "Switch to Admin";
  document.getElementById("reset-workspace").hidden = !isAdmin();

  const openReportsCount = state.reports.filter((r) => r.status === "pending" || r.status === "needs_info").length;
  const verifiedCount = state.reports.filter((r) => r.status === "verified").length;

  const counts = {
    complaints: state.complaints.length,
    campaigns: state.campaigns.length,
    reports: openReportsCount,
    victim: verifiedCount,
  };

  document.getElementById("nav-links").innerHTML = allowedViews().map((v) => {
    const c = counts[v.id];
    const badgeHtml = c !== undefined
      ? `<span class="nav-badge ${v.id === "reports" && c > 0 ? "warn" : ""}">${c}</span>`
      : "";
    return `
      <button type="button" class="nav-item" data-view="${esc(v.id)}">
        ${ICONS[v.icon] || ""}
        <span>${esc(v.label)}</span>
        ${badgeHtml}
      </button>`;
  }).join("");

  const campaignSelect = document.getElementById("filter-campaign");
  if (campaignSelect) {
    const current = ui.filterCampaign;
    campaignSelect.innerHTML = `<option value="">All Campaigns</option>` +
      state.campaigns.map((c) => `<option value="${esc(c.id)}">${esc(c.label)} (${c.size})</option>`).join("");
    campaignSelect.value = current;
  }

  document.getElementById("complaint-form-title").textContent = isAdmin()
    ? "Ingest Bilingual Fraud Complaint"
    : "Report a Fraud Incident";
  document.getElementById("lookup-heading").textContent = isAdmin()
    ? "Identifier Threat Lookup"
    : "Pre-Payment Scam Checker";
}

function renderOverview() {
  const overview = state.overview;
  if (!overview) return;
  const counts = overview.counts;
  const languages = overview.languages || {};
  const riskDist = overview.risk_distribution || { high: 0, medium: 0, low: 0 };
  const totalComplaints = Math.max(counts.complaints || 0, 1);

  if (!isAdmin()) {
    const my = overview.my_counts || { complaints: 0, verified_reports: 0, pending_reports: 0, steps_done: 0, steps_total: 0 };
    const topHubs = (overview.hubs || []).slice(0, 6);
    const activeWaves = (overview.campaigns || []).slice(0, 4);

    document.getElementById("overview").innerHTML = `
      <div class="hero-strip">
        <div>
          <h2>Welcome back, ${esc(auth.user.name)}</h2>
          <p>
            Check suspicious <strong>UPI IDs</strong>, <strong>mobile numbers</strong>, or <strong>payment links</strong> before sending money, file new fraud incidents in Hindi or English, and track your <strong>1930</strong> recovery checklist.
          </p>
        </div>
        <div class="hero-actions">
          <button type="button" class="primary" data-view="complaints">+ File Fraud Report</button>
          <button type="button" class="ghost" data-view="lookup">Check a UPI / Phone</button>
        </div>
      </div>

      <div class="stats">
        <article class="stat clickable" data-view="complaints">
          <div class="stat-top"><span class="stat-label">My Filed Reports</span></div>
          <b class="stat-val">${my.complaints}</b>
          <span class="stat-sub">Click to file or track</span>
        </article>
        <article class="stat clickable" data-view="victim">
          <div class="stat-top"><span class="stat-label">Verified Cases</span></div>
          <b class="stat-val">${my.verified_reports}</b>
          <span class="stat-sub">1930 Helpdesk unlocked</span>
        </article>
        <article class="stat clickable" data-view="complaints">
          <div class="stat-top"><span class="stat-label">Under Review</span></div>
          <b class="stat-val">${my.pending_reports}</b>
          <span class="stat-sub">Awaiting analyst triage</span>
        </article>
        <article class="stat clickable" data-view="victim">
          <div class="stat-top"><span class="stat-label">Recovery Progress</span></div>
          <b class="stat-val">${my.steps_done} / ${my.steps_total || 5}</b>
          <span class="stat-sub">Action steps completed</span>
        </article>
      </div>

      <div class="analytics-grid">
        <article class="panel">
          <div class="panel-head">
            <h2>Active Fraud Alerts</h2>
            <button type="button" class="ghost sm" data-view="campaigns">All Advisories →</button>
          </div>
          <div class="stack-tight">
            ${activeWaves.map((c) => `
              <div class="factor-item">
                <div class="factor-head">
                  <strong>${esc(c.label)}</strong>
                  ${pill(c.lifecycle.stage.toLowerCase(), c.lifecycle.stage)}
                </div>
                <p>${esc(c.lifecycle.reason)}</p>
              </div>`).join("")}
          </div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>High-Risk Identifier Watchlist</h2>
            <button type="button" class="ghost sm" data-view="lookup">Open Scam Checker →</button>
          </div>
          <div class="table-wrap" style="margin-top:0">
            <table>
              <thead><tr><th>Type</th><th>Identifier</th><th>Reports</th><th>Status</th></tr></thead>
              <tbody>
                ${topHubs.map((hub) => `
                  <tr data-lookup="${esc(hub.value)}" tabindex="0" role="button">
                    <td><span class="kind-pill">${esc(kindLabel(hub.kind))}</span></td>
                    <td class="entity">${esc(hub.value)}</td>
                    <td><strong>${hub.degree}</strong> cases</td>
                    <td>${hub.cross_campaign ? pill("bridge", "Cross-Scam Bridge") : pill("medium", "Repeated")}</td>
                  </tr>`).join("")}
              </tbody>
            </table>
          </div>
        </article>
      </div>`;
    return;
  }

  /* Admin Overview */
  const enPct = Math.round(((languages.en || 0) / totalComplaints) * 100);
  const hiPct = Math.round(((languages.hi || 0) / totalComplaints) * 100);
  const mixPct = Math.max(0, 100 - enPct - hiPct);

  const highPct = Math.round(((riskDist.high || 0) / totalComplaints) * 100);
  const medPct = Math.round(((riskDist.medium || 0) / totalComplaints) * 100);
  const lowPct = Math.max(0, 100 - highPct - medPct);

  const hubs = (overview.hubs || []).slice(0, 8).map((hub) => `
    <tr data-lookup="${esc(hub.value)}" tabindex="0" role="button">
      <td><span class="kind-pill">${esc(kindLabel(hub.kind))}</span></td>
      <td class="entity">${esc(hub.value)}</td>
      <td><strong>${hub.degree}</strong> complaints</td>
      <td>${hub.cross_campaign ? pill("bridge", "Cross-Campaign Bridge") : pill("low", "Single Campaign")}</td>
      <td><button type="button" class="ghost sm" data-lookup-btn="${esc(hub.value)}">Investigate →</button></td>
    </tr>`).join("");

  const networks = (overview.networks || []).map((network) => `
    <article class="card">
      <div class="card-top">
        <h2>${esc(network.theme_labels.join(" + "))}</h2>
        <span class="pill active">${network.size} linked reports</span>
      </div>
      <p class="reason-quote">${esc(network.summary)}</p>
      <div class="entity-chips">
        ${(network.shared || []).slice(0, 4).map((s) => `
          <button type="button" class="entity-chip" data-lookup-btn="${esc(s.value)}">
            ${esc(kindLabel(s.kind))}: ${esc(s.value)} ${s.cross_campaign ? "· Bridge" : ""}
          </button>`).join("")}
      </div>
      <button type="button" class="ghost sm" data-network="${esc(network.id)}">Inspect on Fraud Graph →</button>
    </article>`).join("");

  document.getElementById("overview").innerHTML = `
    <div class="hero-strip">
      <div>
        <h2>National Complaint Intelligence Summary</h2>
        <p>
          Tracking <strong>${counts.complaints}</strong> bilingual citizen complaints across <strong>${counts.campaigns}</strong> fraud waves totaling <strong>${formatInr(counts.total_amount_inr)}</strong> in reported losses, with <strong>${counts.networks}</strong> connected mule networks and <strong>${counts.open_reports}</strong> case(s) awaiting analyst review.
        </p>
      </div>
      <div class="hero-actions">
        <button type="button" class="primary" data-view="reports">Review Queue (${counts.open_reports})</button>
        <button type="button" class="ghost" data-view="network">Open Fraud Graph</button>
      </div>
    </div>

    <div class="stats">
      <article class="stat clickable" data-view="complaints">
        <div class="stat-top"><span class="stat-label">Total Complaints</span></div>
        <b class="stat-val">${counts.complaints}</b>
        <span class="stat-sub">Bilingual corpus</span>
      </article>
      <article class="stat clickable" data-view="campaigns">
        <div class="stat-top"><span class="stat-label">Fraud Campaigns</span></div>
        <b class="stat-val">${counts.campaigns}</b>
        <span class="stat-sub">Active &amp; resurgent waves</span>
      </article>
      <article class="stat clickable" data-view="network">
        <div class="stat-top"><span class="stat-label">Linked Networks</span></div>
        <b class="stat-val">${counts.networks}</b>
        <span class="stat-sub">Shared identifier clusters</span>
      </article>
      <article class="stat clickable" data-quick-risk="high">
        <div class="stat-top"><span class="stat-label">High-Confidence Risks</span></div>
        <b class="stat-val">${counts.high_confidence}</b>
        <span class="stat-sub">Score ≥70 &amp; conf ≥75%</span>
      </article>
      <article class="stat clickable" data-view="reports">
        <div class="stat-top"><span class="stat-label">Open Queue</span></div>
        <b class="stat-val">${counts.open_reports}</b>
        <span class="stat-sub">Pending / needs info</span>
      </article>
    </div>

    <div class="analytics-grid">
      <article class="panel">
        <div class="panel-head">
          <h2>Language &amp; Script Mix</h2>
          <span class="muted">${counts.complaints} total reports</span>
        </div>
        <div class="stacked-bar" aria-label="Language distribution">
          <div class="bar-seg" style="width:${enPct}%; background:#0f6e59" title="English ${enPct}%"></div>
          <div class="bar-seg" style="width:${hiPct}%; background:#1d4ed8" title="Hindi ${hiPct}%"></div>
          <div class="bar-seg" style="width:${mixPct}%; background:#d97706" title="Mixed ${mixPct}%"></div>
        </div>
        <div class="legend-grid">
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#0f6e59"></i> English</span>
            <strong>${languages.en || 0} <span class="muted">(${enPct}%)</span></strong>
          </div>
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#1d4ed8"></i> हिंदी (Hindi)</span>
            <strong>${languages.hi || 0} <span class="muted">(${hiPct}%)</span></strong>
          </div>
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#d97706"></i> Mixed</span>
            <strong>${languages.mixed || 0} <span class="muted">(${mixPct}%)</span></strong>
          </div>
        </div>
      </article>

      <article class="panel">
        <div class="panel-head">
          <h2>Risk Distribution &amp; Exposure</h2>
          <strong>${formatInr(counts.total_amount_inr)}</strong>
        </div>
        <div class="stacked-bar" aria-label="Risk distribution">
          <div class="bar-seg" style="width:${highPct}%; background:#b91c1c" title="High risk ${highPct}%"></div>
          <div class="bar-seg" style="width:${medPct}%; background:#d97706" title="Medium risk ${medPct}%"></div>
          <div class="bar-seg" style="width:${lowPct}%; background:#0f6e59" title="Low risk ${lowPct}%"></div>
        </div>
        <div class="legend-grid">
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#b91c1c"></i> High Risk</span>
            <strong>${riskDist.high || 0} <span class="muted">(${highPct}%)</span></strong>
          </div>
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#d97706"></i> Medium</span>
            <strong>${riskDist.medium || 0} <span class="muted">(${medPct}%)</span></strong>
          </div>
          <div class="legend-item">
            <span class="legend-item-top"><i class="swatch" style="background:#0f6e59"></i> Low Risk</span>
            <strong>${riskDist.low || 0} <span class="muted">(${lowPct}%)</span></strong>
          </div>
        </div>
      </article>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Shared-Identifier Hubs &amp; Bridges</h2>
        <span class="muted">Click any row to inspect forensic threat details</span>
      </div>
      <div class="table-wrap" style="margin-top:0; box-shadow:none">
        <table>
          <thead><tr><th>Kind</th><th>Identifier</th><th>Mentions</th><th>Bridge Status</th><th>Action</th></tr></thead>
          <tbody>${hubs}</tbody>
        </table>
      </div>
    </div>

    <div class="cards">${networks}</div>`;
}

function renderComplaints() {
  const q = ui.complaintSearch.trim().toLowerCase();
  let rows = state.complaints.filter((row) => {
    if (ui.filterCampaign && row.campaign_id !== ui.filterCampaign) return false;
    if (ui.filterRisk && row.risk.band !== ui.filterRisk) return false;
    if (ui.filterLang && row.language !== ui.filterLang) return false;
    if (q) {
      const hay = [
        row.id,
        row.text,
        row.campaign_theme,
        ...(row.entities?.upi_ids || []),
        ...(row.entities?.phones || []),
        ...(row.entities?.hosts || []),
        ...(row.entities?.apps || []),
      ].join(" ").toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  rows = [...rows].sort((a, b) => {
    if (ui.complaintSort === "risk") return b.risk.score - a.risk.score || b.risk.confidence - a.risk.confidence;
    if (ui.complaintSort === "confidence") return b.risk.confidence - a.risk.confidence || b.risk.score - a.risk.score;
    if (ui.complaintSort === "amount") return (b.entities?.amount_inr || 0) - (a.entities?.amount_inr || 0);
    return (b.date || "").localeCompare(a.date || "") || b.id.localeCompare(a.id);
  });

  const activeFilters = [];
  if (ui.filterCampaign) {
    const camp = state.campaigns.find((c) => c.id === ui.filterCampaign);
    activeFilters.push(`Campaign: ${camp ? camp.label : ui.filterCampaign}`);
  }
  if (ui.filterRisk) activeFilters.push(`Risk: ${ui.filterRisk.toUpperCase()}`);
  if (ui.filterLang) activeFilters.push(`Language: ${langLabel(ui.filterLang)}`);
  if (q) activeFilters.push(`Query: "${q}"`);

  document.getElementById("filter-note").innerHTML = activeFilters.length
    ? `<div class="chip-row" style="margin-top:12px">
        <span class="muted">Showing <strong>${rows.length}</strong> of ${state.complaints.length} complaints (${esc(activeFilters.join(" · "))})</span>
        <button type="button" class="ghost sm" id="clear-filter">Reset Filters ✕</button>
      </div>`
    : `<p class="muted" style="margin-top:12px">Showing <strong>${rows.length}</strong> complaint(s). Click any row to inspect full forensics.</p>`;

  if (!rows.length) {
    document.getElementById("complaint-rows").innerHTML = `
      <div class="panel empty-state" style="margin-top:14px">
        <strong>No matching complaints</strong>
        <p>${isAdmin() ? "Try adjusting your filters or submit a new complaint above." : "Submit a new complaint above to see real-time entity extraction and campaign matching."}</p>
      </div>`;
    return;
  }

  document.getElementById("complaint-rows").innerHTML = `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Case</th>
            <th>Language</th>
            <th>Campaign</th>
            <th>Extracted Signals</th>
            <th>Risk &amp; Confidence</th>
            <th>Verification</th>
            <th>Narrative</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((row) => {
            const upi = row.entities?.upi_ids?.[0];
            const phone = row.entities?.phones?.[0];
            const amt = row.entities?.amount_inr;
            const excerpt = row.text.length > 130 ? `${row.text.slice(0, 130)}…` : row.text;
            const repLabel = row.report_status ? row.report_status.replace("_", " ") : "unassigned";
            const repClass = row.report_status || "dormant";
            return `
              <tr data-complaint="${esc(row.id)}" tabindex="0" role="button">
                <td>
                  <strong class="entity">${esc(row.id)}</strong>
                  <div class="muted">${esc(row.date)}</div>
                </td>
                <td><span class="lang-pill ${esc(row.language)}">${esc(langLabel(row.language))}</span></td>
                <td>${esc(row.campaign_theme ? (state.campaigns.find((c) => c.id === row.campaign_id)?.label || row.campaign_theme) : "Unlinked")}</td>
                <td>
                  <div class="entity-chips">
                    ${upi ? `<span class="entity-chip">${esc(upi)}</span>` : ""}
                    ${phone ? `<span class="entity-chip">${esc(phone)}</span>` : ""}
                    ${amt ? `<span class="pill low">${formatInr(amt)}</span>` : ""}
                  </div>
                </td>
                <td>
                  <div>${pill(row.risk.band, `${row.risk.score} · ${row.risk.band.toUpperCase()}`)}</div>
                  <div class="muted" style="font-size:0.75rem;margin-top:3px">Conf: ${Math.round(row.risk.confidence * 100)}%</div>
                </td>
                <td>${pill(repClass, repLabel)}</td>
                <td class="excerpt">${formatComplaintText(excerpt, false)}</td>
              </tr>`;
          }).join("")}
        </tbody>
      </table>
    </div>`;
}

function renderCampaigns() {
  const stages = ["", "ACTIVE", "EMERGING", "RESURGENT", "DORMANT", "DECLINED"];
  document.getElementById("campaign-controls").innerHTML = `
    <div class="chip-row">
      <span class="chips-label">Lifecycle stage:</span>
      ${stages.map((st) => `
        <button type="button" class="chip-btn ${ui.campaignStage === st ? "active" : ""}" data-stage="${esc(st)}">
          ${st || "All Waves"}
        </button>`).join("")}
    </div>
    <span class="muted">${state.campaigns.length} detected fraud campaign(s)</span>`;

  const list = state.campaigns.filter((c) => !ui.campaignStage || c.lifecycle.stage === ui.campaignStage);
  document.getElementById("campaign-list").innerHTML = list.map((campaign) => {
    const total = Math.max(campaign.size, 1);
    const enPct = Math.round(((campaign.languages.en || 0) / total) * 100);
    const hiPct = Math.round(((campaign.languages.hi || 0) / total) * 100);
    const mixPct = Math.max(0, 100 - enPct - hiPct);
    const indicators = [
      ...(campaign.top_upi || []).slice(0, 2).map((u) => ({ kind: "UPI", value: u.value })),
      ...(campaign.top_phones || []).slice(0, 1).map((p) => ({ kind: "Phone", value: p.value })),
      ...(campaign.top_hosts || []).slice(0, 1).map((h) => ({ kind: "Site", value: h.value })),
    ];
    return `
      <article class="card" style="border-top-color:${esc(campaign.color)}">
        <div class="card-top">
          <h2>${esc(campaign.label)}</h2>
          ${pill(campaign.lifecycle.stage.toLowerCase(), campaign.lifecycle.stage)}
        </div>
        <p class="reason-quote">${esc(campaign.lifecycle.reason)}</p>

        <div class="metrics-grid">
          <div class="metric-box"><span>Reports</span><strong>${campaign.size} cases</strong></div>
          <div class="metric-box"><span>Reported Loss</span><strong>${formatInr(campaign.amount_inr)}</strong></div>
          <div class="metric-box"><span>Peak Risk</span><strong>${campaign.top_score || 0} / 100</strong></div>
          <div class="metric-box"><span>Window</span><strong>${esc(campaign.date_range[0])} → ${esc(campaign.date_range[1])}</strong></div>
        </div>

        <div>
          <div class="meter-label">
            <span>Language mix</span>
            <span>EN ${campaign.languages.en || 0} · HI ${campaign.languages.hi || 0} · Mix ${campaign.languages.mixed || 0}</span>
          </div>
          <div class="stacked-bar" style="height:7px;margin:5px 0 0">
            <div class="bar-seg" style="width:${enPct}%;background:#0f6e59"></div>
            <div class="bar-seg" style="width:${hiPct}%;background:#1d4ed8"></div>
            <div class="bar-seg" style="width:${mixPct}%;background:#d97706"></div>
          </div>
        </div>

        <div class="entity-chips">
          ${indicators.map((ind) => `
            <button type="button" class="entity-chip" data-lookup-btn="${esc(ind.value)}" title="Check ${esc(ind.value)}">
              ${esc(ind.kind)}: ${esc(ind.value)}
            </button>`).join("")}
        </div>

        <div style="margin-top:auto">
          ${isAdmin()
            ? `<button type="button" class="ghost sm" data-filter="${esc(campaign.id)}">Filter Matching Complaints →</button>`
            : `<button type="button" class="ghost sm" data-lookup-btn="${esc(indicators[0]?.value || "")}">Verify Top Indicator →</button>`}
        </div>
      </article>`;
  }).join("") || `<div class="panel empty-state"><strong>No campaigns match this stage.</strong></div>`;
}

function renderNetwork() {
  if (!isAdmin()) return;
  const nets = state.overview?.networks || [];
  document.getElementById("graph-network-filters").innerHTML = `
    <button type="button" class="chip-btn ${!ui.network ? "active" : ""}" data-network="">All Networks (${nets.length})</button>
    ${nets.map((n) => `
      <button type="button" class="chip-btn ${ui.network === n.id ? "active" : ""}" data-network="${esc(n.id)}">
        ${esc(n.id.toUpperCase())}: ${esc(n.theme_labels.join(" + "))}
      </button>`).join("")}`;

  drawGraph(ui.network, ui.graphSearch);

  document.getElementById("network-list").innerHTML = nets.map((network) => `
    <article class="card">
      <div class="card-top">
        <h2>${esc(network.theme_labels.join(" + "))}</h2>
        <span class="pill active">${network.size} nodes</span>
      </div>
      <p class="reason-quote">${esc(network.summary)}</p>
      <div class="entity-chips">
        ${(network.shared || []).slice(0, 6).map((item) => `
          <button type="button" class="entity-chip" data-lookup-btn="${esc(item.value)}">
            ${esc(kindLabel(item.kind))}: ${esc(item.value)} (${item.degree})${item.cross_campaign ? " · Bridge" : ""}
          </button>`).join("")}
      </div>
      <button type="button" class="ghost sm" data-network="${esc(network.id)}">
        ${ui.network === network.id ? "Clear Focus" : "Focus Network on Graph"}
      </button>
    </article>`).join("");
}

function drawGraph(highlightNetwork, searchQuery = "") {
  const svg = document.getElementById("graph");
  if (!svg) return;
  svg.replaceChildren();

  const w = 1000 / ui.graphZoom;
  const h = 700 / ui.graphZoom;
  const vx = (1000 - w) / 2;
  const vy = (700 - h) / 2;
  svg.setAttribute("viewBox", `${vx} ${vy} ${w} ${h}`);

  const q = searchQuery.trim().toLowerCase();
  const byId = Object.fromEntries(state.graph.nodes.map((node) => [node.id, node]));

  const nodeMatchesSearch = (node) => {
    if (!q) return true;
    return `${node.id} ${node.label} ${node.theme || ""}`.toLowerCase().includes(q);
  };

  for (const edge of state.graph.edges) {
    const source = byId[edge.source];
    const target = byId[edge.target];
    if (!source || !target) continue;
    const netDim = highlightNetwork && source.network_id !== highlightNetwork;
    const searchDim = q && !nodeMatchesSearch(source) && !nodeMatchesSearch(target);
    const dim = netDim || searchDim;
    svg.appendChild(svgEl("line", {
      x1: source.x, y1: source.y, x2: target.x, y2: target.y,
      stroke: edge.cross ? "#b91c1c" : "#cbd5e1",
      "stroke-width": edge.cross ? "2" : "1.2",
      "stroke-dasharray": edge.cross ? "4 2" : "none",
      opacity: dim ? "0.1" : "0.85",
    }));
  }

  for (const node of state.graph.nodes) {
    if (node.kind === "label") {
      const text = svgEl("text", {
        x: node.x, y: node.y, "text-anchor": "middle", fill: node.color,
        "font-size": "14", "font-weight": "750",
      });
      text.textContent = node.label;
      svg.appendChild(text);
      continue;
    }

    const netDim = highlightNetwork && node.network_id && node.network_id !== highlightNetwork;
    const searchDim = q && !nodeMatchesSearch(node);
    const dim = netDim || searchDim;

    const group = svgEl("g", {
      "data-nid": node.id,
      opacity: dim ? "0.14" : "1",
      style: "cursor:pointer",
    });

    if (node.kind === "complaint") {
      group.appendChild(svgEl("circle", {
        cx: node.x, cy: node.y, r: node.network_id ? "7.5" : "5.5",
        fill: node.color, stroke: "#ffffff", "stroke-width": "1.6",
      }));
    } else {
      const s = node.cross_campaign ? 9.5 : 7;
      if (node.cross_campaign) {
        group.appendChild(svgEl("circle", {
          cx: node.x, cy: node.y, r: "14",
          fill: "rgba(185, 28, 28, 0.12)",
          stroke: "rgba(185, 28, 28, 0.35)",
          "stroke-width": "1",
        }));
      }
      group.appendChild(svgEl("polygon", {
        points: `${node.x},${node.y - s} ${node.x + s},${node.y} ${node.x},${node.y + s} ${node.x - s},${node.y}`,
        fill: node.cross_campaign ? "#fee2e2" : "#ffffff",
        stroke: node.cross_campaign ? "#b91c1c" : "#1e293b",
        "stroke-width": node.cross_campaign ? "2.4" : "1.5",
      }));
    }
    svg.appendChild(group);
  }
}

function renderReports() {
  if (!isAdmin()) return;
  const counts = {
    all: state.reports.length,
    pending: state.reports.filter((r) => r.status === "pending").length,
    needs_info: state.reports.filter((r) => r.status === "needs_info").length,
    verified: state.reports.filter((r) => r.status === "verified").length,
    rejected: state.reports.filter((r) => r.status === "rejected").length,
  };
  const tabs = [
    ["all", `All (${counts.all})`],
    ["pending", `Pending (${counts.pending})`],
    ["needs_info", `Needs Info (${counts.needs_info})`],
    ["verified", `Verified (${counts.verified})`],
    ["rejected", `Rejected (${counts.rejected})`],
  ];
  document.getElementById("report-filters").innerHTML = `
    <div class="chip-row">
      ${tabs.map(([id, label]) => `
        <button type="button" class="chip-btn ${ui.reportFilter === id ? "active" : ""}" data-report-filter="${id}">
          ${esc(label)}
        </button>`).join("")}
    </div>
    <span class="muted">Automated 5-point checks assist analyst verification</span>`;

  const list = state.reports.filter((r) => ui.reportFilter === "all" || r.status === ui.reportFilter);
  document.getElementById("report-list").innerHTML = list.map((report) => `
    <article class="panel report-card">
      <div class="report-head">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <h2 class="entity">${esc(report.id)} · ${esc(report.complaint_id)}</h2>
            ${pill(report.status, report.status.replace("_", " ").toUpperCase())}
            <span class="lang-pill ${esc(report.language)}">${esc(langLabel(report.language))}</span>
          </div>
          <p class="muted" style="margin-top:4px">
            ${report.suggested_status === "pending"
              ? "✓ All automated verification checks passed — ready for analyst confirmation."
              : "⚠ Automated checks flagged missing or duplicate evidence."}
          </p>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
          ${pill(report.risk.band, `Risk ${report.risk.score}`)}
          ${pill(report.risk.confidence_label, `Conf ${Math.round(report.risk.confidence * 100)}%`)}
          <button type="button" class="ghost sm" data-inspect-complaint="${esc(report.complaint_id)}">Inspect Full Case</button>
        </div>
      </div>

      <div class="narrative-box">${formatComplaintText(report.full_text || report.excerpt)}</div>

      <div class="check-grid">
        ${report.checks.map((check) => {
          const icon = check.status === "pass" ? "✓" : check.status === "warn" ? "!" : "✕";
          return `
            <div class="check-tile ${esc(check.status)}">
              <span class="check-icon">${icon}</span>
              <div><strong>${esc(check.id.toUpperCase())}</strong><br>${esc(check.detail)}</div>
            </div>`;
        }).join("")}
      </div>

      <div class="decision-bar">
        <div class="field">
          <label for="note-${esc(report.id)}">Analyst Verification Note</label>
          <input id="note-${esc(report.id)}" data-note="${esc(report.id)}" type="text" value="${esc(report.analyst_note || "")}" placeholder="Record verification rationale or missing evidence instructions…">
        </div>
        <div class="sample-chips">
          <span class="chips-label">Quick notes:</span>
          <button type="button" class="chip-btn" data-quick-note="${esc(report.id)}" data-note-text="Cross-campaign identifiers verified across multiple reports.">Cross-campaign verified</button>
          <button type="button" class="chip-btn" data-quick-note="${esc(report.id)}" data-note-text="Please upload UPI transaction UTR and payment screenshot.">Request UTR screenshot</button>
          <button type="button" class="chip-btn" data-quick-note="${esc(report.id)}" data-note-text="Duplicate submission or insufficient fraud indicator.">Duplicate / No action</button>
        </div>
        <div class="decision-actions">
          <button type="button" class="primary" data-decide="${esc(report.id)}" data-status="verified">✓ Verify &amp; Open Victim Desk</button>
          <button type="button" class="ghost" data-decide="${esc(report.id)}" data-status="needs_info">? Needs Info</button>
          <button type="button" class="danger-btn" data-decide="${esc(report.id)}" data-status="rejected">✕ Reject</button>
        </div>
      </div>
    </article>`).join("") || `<div class="panel empty-state"><strong>No cases in this filter</strong><p>Switch filter tabs above or open a report from the Complaints table.</p></div>`;
}

function renderVictim() {
  const verified = state.reports.filter((report) => report.status === "verified");
  document.getElementById("victim-list").innerHTML = verified.map((report) => {
    const doneCount = report.steps.filter((s) => s.done).length;
    const pct = Math.round((doneCount / Math.max(report.steps.length, 1)) * 100);
    return `
      <article class="panel report-card">
        <div class="report-head">
          <div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <h2 class="entity">${esc(report.id)} · Case ${esc(report.complaint_id)}</h2>
              ${pill("verified", "VERIFIED")}
              ${report.campaign_theme ? pill("active", report.campaign_theme.toUpperCase()) : ""}
            </div>
            ${report.analyst_note ? `<p class="muted" style="margin-top:5px"><strong>Analyst Verdict:</strong> ${esc(report.analyst_note)}</p>` : ""}
          </div>
          <div class="case-progress">
            <div class="progress-bar"><span style="width:${pct}%"></span></div>
            <strong>${doneCount}/${report.steps.length} (${pct}%)</strong>
          </div>
        </div>

        <div class="narrative-box">${formatComplaintText(report.full_text || report.excerpt)}</div>

        <div class="step-list">
          ${report.steps.map((step, idx) => `
            <div class="step-card ${step.done ? "is-done" : ""}">
              <div class="step-num">${step.done ? "✓" : `0${idx + 1}`}</div>
              <div class="step-body">
                <div class="step-head">
                  <h3>${esc(step.title)}</h3>
                  ${pill(step.done ? "verified" : "pending", step.done ? "Completed" : "Action Needed")}
                </div>
                <p>${formatStepDetail(step.detail)}</p>
                ${step.evidence_ref ? `<div class="evidence-tag">Saved Evidence Ref: ${esc(step.evidence_ref)}</div>` : ""}
                <div class="step-controls">
                  <input data-step-note="${esc(report.id)}:${esc(step.id)}" type="text" value="${esc(step.note || "")}" placeholder="Record UTR number, file name, or bank dispute reference…">
                  <button type="button" class="${step.done ? "ghost sm" : "primary sm"}" data-step="${esc(report.id)}:${esc(step.id)}" data-done="${step.done ? "false" : "true"}">
                    ${step.done ? "Reopen Step" : "Save &amp; Mark Done"}
                  </button>
                </div>
              </div>
            </div>`).join("")}
        </div>
      </article>`;
  }).join("") || `
    <div class="panel empty-state">
      <strong>No verified cases yet</strong>
      <p>${isAdmin() ? "Verify a report in the Verification Queue to unlock victim recovery steps." : "Once an analyst verifies your submitted report, your step-by-step 1930 recovery checklist will appear here."}</p>
    </div>`;
}

function render() {
  renderChrome();
  renderOverview();
  renderComplaints();
  renderCampaigns();
  if (isAdmin()) {
    renderNetwork();
    renderReports();
  }
  renderVictim();
}

function show(view) {
  const allowed = allowedViews();
  const target = allowed.find((v) => v.id === view) || allowed[0];
  ui.view = target.id;
  document.querySelectorAll(".view").forEach((section) => {
    section.hidden = section.id !== ui.view;
  });
  document.querySelectorAll("#nav-links [data-view]").forEach((button) => {
    if (button.dataset.view === ui.view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  document.getElementById("page-title").textContent = target.title;
  document.getElementById("workspace-kicker").textContent = target.kicker;
  document.getElementById("sidebar").classList.remove("open");
  if (location.hash !== `#${ui.view}`) history.replaceState(null, "", `#${ui.view}`);
}

/* ==================== DRAWER & LOOKUP HTML ==================== */
function openDrawer(title, html) {
  document.getElementById("drawer-title").textContent = title;
  document.getElementById("drawer-body").innerHTML = html;
  document.getElementById("drawer").hidden = false;
  document.body.classList.add("drawer-open");
}

function closeDrawer() {
  document.getElementById("drawer").hidden = true;
  document.body.classList.remove("drawer-open");
}

function complaintHtml(row) {
  const entities = row.entities || {};
  const entityBlocks = [
    ["UPI Handles", entities.upi_ids || []],
    ["Mobile Numbers", entities.phones || []],
    ["Websites", entities.hosts || []],
    ["Impersonated Apps", entities.apps || []],
  ].filter(([, vals]) => vals.length);

  const existing = state.reports.find((report) => report.complaint_id === row.id);
  const scorePct = Math.min(100, Math.max(0, row.risk.score));
  const confPct = Math.round(row.risk.confidence * 100);

  return `
    <div style="display:flex;gap:7px;flex-wrap:wrap;align-items:center">
      <span class="lang-pill ${esc(row.language)}">${esc(langLabel(row.language))}</span>
      <span class="pill">${esc(row.date)}</span>
      ${row.campaign_theme ? pill("active", row.campaign_theme.toUpperCase()) : pill("dormant", "Unlinked")}
      ${existing ? pill(existing.status, `${existing.id} · ${existing.status.replace("_", " ")}`) : ""}
    </div>

    <div class="drawer-section">
      <h3>Incident Narrative</h3>
      <div class="narrative-box">${formatComplaintText(row.text)}</div>
    </div>

    <div class="drawer-section">
      <h3>Extracted Indicators &amp; Loss</h3>
      <div class="entity-grid">
        <div class="entity-cell">
          <strong>Reported Loss</strong>
          <span class="pill ${entities.amount_inr ? "high" : ""}">${formatInr(entities.amount_inr)}</span>
        </div>
        ${entityBlocks.map(([label, vals]) => `
          <div class="entity-cell">
            <strong>${esc(label)}</strong>
            <div class="entity-chips">
              ${vals.map((v) => `<button type="button" class="entity-chip" data-lookup-btn="${esc(v)}">${esc(v)}</button>`).join("")}
            </div>
          </div>`).join("")}
      </div>
    </div>

    <div class="drawer-section">
      <h3>Risk &amp; Signal Confidence</h3>
      <div class="meter-block">
        <div class="meter-label"><span>Threat Score</span><span>${row.risk.score} / 100 (${esc(row.risk.band.toUpperCase())})</span></div>
        <div class="meter-track"><div class="meter-fill ${esc(row.risk.band)}" style="width:${scorePct}%"></div></div>
        <div class="meter-label"><span>Signal Confidence</span><span>${confPct}% (${esc(row.risk.confidence_label.toUpperCase())})</span></div>
        <div class="meter-track"><div class="meter-fill" style="width:${confPct}%"></div></div>
      </div>
    </div>

    <div class="drawer-section">
      <h3>Bilingual Intelligence Summary</h3>
      <div class="bilingual-box">
        <div class="summary-en">${esc(row.risk.summary)}</div>
        <div class="summary-hi">
          <span class="summary-hi-label">हिंदी सारांश</span>
          ${esc(row.risk.summary_hi)}
        </div>
      </div>
    </div>

    ${row.risk.factors?.length ? `
      <div class="drawer-section">
        <h3>Contributing Risk Factors</h3>
        <div class="factor-list">
          ${row.risk.factors.map((f) => `
            <div class="factor-item">
              <div class="factor-head"><strong>${esc(f.name)}</strong><span class="factor-pts">+${f.weight} pts</span></div>
              <p>${esc(f.detail)}</p>
            </div>`).join("")}
        </div>
      </div>` : ""}

    <div class="disclaimer-box">${esc(row.risk.disclaimer)}</div>

    ${existing && existing.status === "verified" && !isAdmin()
      ? `<button type="button" class="primary full-btn" data-view="victim" onclick="document.getElementById('drawer-close').click()">Open ${esc(existing.id)} in Victim Helpdesk →</button>`
      : `<button type="button" class="primary full-btn" data-open-report="${esc(row.id)}">
          ${existing
            ? (isAdmin() ? `Open ${esc(existing.id)} in Verification` : `Verification Status: ${esc(existing.status.replace("_", " ").toUpperCase())}`)
            : "Submit to Verification Queue"}
        </button>`}`;
}

function explanationHtml(result) {
  const ex = result.explanation;
  const confPct = Math.round(ex.confidence * 100);
  return `
    <article class="panel stack-tight" style="margin-top:16px">
      <div class="report-head">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <span class="kind-pill">${esc(kindLabel(result.kind))}</span>
            <h2 class="entity" style="font-size:1.25rem">${esc(result.value)}</h2>
            <button type="button" class="ghost sm" data-copy-text="${esc(result.value)}">Copy</button>
          </div>
          <p class="muted" style="margin-top:5px">
            ${result.found
              ? `Matched across <strong>${result.complaint_count}</strong> active complaint(s)${result.verified_reports?.length ? ` · Cited in verified <strong>${esc(result.verified_reports.join(", "))}</strong>` : ""}.`
              : "No prior fraud reports or registry flags found for this identifier."}
          </p>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${result.cross_campaign ? pill("bridge", "CROSS-CAMPAIGN BRIDGE") : ""}
          ${pill(ex.band, `Risk ${ex.score}/100`)}
          ${pill(ex.confidence_label, `Conf ${confPct}%`)}
        </div>
      </div>

      ${result.registry?.length ? `
        <div class="check-tile fail">
          <span class="check-icon">⚠</span>
          <div><strong>${esc(result.registry[0].source)}:</strong> ${esc(result.registry[0].note)}</div>
        </div>` : ""}

      <div class="analytics-grid" style="margin-bottom:0">
        <div class="meter-block">
          <div class="meter-label"><span>Risk Score</span><span>${ex.score} / 100</span></div>
          <div class="meter-track"><div class="meter-fill ${esc(ex.band)}" style="width:${ex.score}%"></div></div>
        </div>
        <div class="meter-block">
          <div class="meter-label"><span>Signal Confidence</span><span>${confPct}% (${esc(ex.confidence_label.toUpperCase())})</span></div>
          <div class="meter-track"><div class="meter-fill" style="width:${confPct}%"></div></div>
        </div>
      </div>

      <div class="bilingual-box">
        <div class="summary-en">${esc(ex.summary)}</div>
        <div class="summary-hi">
          <span class="summary-hi-label">हिंदी सलाह / सारांश</span>
          ${esc(ex.summary_hi)}
        </div>
      </div>

      ${(ex.factors || []).length ? `
        <div class="factor-list">
          ${ex.factors.map((f) => `
            <div class="factor-item">
              <div class="factor-head"><strong>${esc(f.name)}</strong><span class="factor-pts">+${f.weight} pts</span></div>
              <p>${esc(f.detail)}</p>
            </div>`).join("")}
        </div>` : ""}

      ${isAdmin() && result.complaints?.length ? `
        <div>
          <h3 style="margin-bottom:8px">Linked Complaints in Corpus</h3>
          <div class="entity-chips">
            ${result.complaints.map((c) => `
              <button type="button" class="entity-chip" data-inspect-complaint="${esc(c.id)}">
                ${esc(c.id)} · ${esc(c.date)} · ${esc(c.language)}
              </button>`).join("")}
          </div>
        </div>` : ""}

      ${!isAdmin() ? `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
          <span class="muted">Encountered a suspicious transaction with this identifier?</span>
          <button type="button" class="primary sm" data-report-identifier="${esc(result.value)}">Report Incident Involving This Identifier</button>
        </div>` : ""}

      <div class="disclaimer-box">${esc(ex.disclaimer)}</div>
    </article>`;
}

async function lookupValue(value) {
  if (!value) return;
  document.getElementById("lookup-input").value = value;
  show("lookup");
  const result = await api("/api/lookup", {
    method: "POST",
    body: JSON.stringify({ identifier: value }),
  });
  document.getElementById("lookup-result").innerHTML = explanationHtml(result);
}

function svgEl(name, attrs) {
  const node = document.createElementNS(svgNS, name);
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, String(value));
  return node;
}

/* ==================== AUTH FLOW ==================== */
function renderAuthGate(errorMsg = "") {
  document.getElementById("app-shell").hidden = true;
  document.getElementById("auth-gate").hidden = false;
  closeDrawer();
  const errEl = document.getElementById("auth-error");
  if (errorMsg) {
    errEl.textContent = errorMsg;
    errEl.hidden = false;
  } else {
    errEl.hidden = true;
  }
}

async function signInWith(username, password) {
  const res = await api("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  saveSession(res.token, res.user);
  ui.filterCampaign = "";
  ui.filterRisk = "";
  ui.filterLang = "";
  ui.network = null;
  await refresh();
  render();
  show("overview");
  setStatus(`Signed in as ${res.user.name} (${res.user.role.toUpperCase()}).`);
}

async function initSession() {
  if (!auth.token) {
    renderAuthGate();
    return;
  }
  try {
    const me = await api("/api/auth/me");
    auth.user = me.user;
    localStorage.setItem("payrakh_user", JSON.stringify(me.user));
    await refresh();
    render();
    show(location.hash.slice(1) || "overview");
  } catch {
    clearSession();
    renderAuthGate();
  }
}

/* ==================== EVENT LISTENERS ==================== */
document.querySelectorAll("[data-auth-tab]").forEach((tab) => {
  tab.addEventListener("click", () => {
    const mode = tab.dataset.authTab;
    document.querySelectorAll("[data-auth-tab]").forEach((t) => {
      const active = t.dataset.authTab === mode;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", String(active));
    });
    document.getElementById("login-form").hidden = mode !== "login";
    document.getElementById("register-form").hidden = mode !== "register";
    document.getElementById("auth-error").hidden = true;
  });
});

document.querySelectorAll(".toggle-pw").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.target);
    const showPw = input.type === "password";
    input.type = showPw ? "text" : "password";
    btn.textContent = showPw ? "Hide" : "Show";
  });
});

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("auth-error").hidden = true;
  try {
    await signInWith(
      document.getElementById("login-username").value,
      document.getElementById("login-password").value
    );
  } catch (err) {
    renderAuthGate(err.message);
  }
});

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("auth-error").hidden = true;
  try {
    const res = await api("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("reg-name").value,
        username: document.getElementById("reg-username").value,
        password: document.getElementById("reg-password").value,
      }),
    });
    saveSession(res.token, res.user);
    await refresh();
    render();
    show("overview");
    setStatus(`Account created. Welcome to PAYRAKHSHAK, ${res.user.name}.`);
  } catch (err) {
    renderAuthGate(err.message);
  }
});

document.querySelectorAll("[data-quick-login]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const target = btn.dataset.quickLogin;
    try {
      await signInWith(target === "admin" ? "admin" : "citizen", target === "admin" ? "admin@2026" : "user@2026");
    } catch (err) {
      renderAuthGate(err.message);
    }
  });
});

document.getElementById("logout-btn").addEventListener("click", () => {
  clearSession();
  renderAuthGate();
});

document.getElementById("switch-role-btn").addEventListener("click", async () => {
  try {
    closeDrawer();
    if (isAdmin()) {
      await signInWith("citizen", "user@2026");
    } else {
      await signInWith("admin", "admin@2026");
    }
  } catch (err) {
    setStatus(err.message, true);
  }
});

document.getElementById("mobile-menu-btn").addEventListener("click", () => {
  document.getElementById("sidebar").classList.toggle("open");
});

document.getElementById("quick-search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const val = document.getElementById("quick-search-input").value.trim();
  if (!val) return;
  try {
    await lookupValue(val);
    document.getElementById("quick-search-input").value = "";
  } catch (err) {
    setStatus(err.message, true);
  }
});

document.getElementById("complaint-text").addEventListener("input", updateLivePreview);

document.getElementById("complaint-search").addEventListener("input", (e) => {
  ui.complaintSearch = e.target.value;
  renderComplaints();
});
document.getElementById("filter-risk").addEventListener("change", (e) => {
  ui.filterRisk = e.target.value;
  renderComplaints();
});
document.getElementById("filter-lang").addEventListener("change", (e) => {
  ui.filterLang = e.target.value;
  renderComplaints();
});
document.getElementById("filter-campaign").addEventListener("change", (e) => {
  ui.filterCampaign = e.target.value;
  renderComplaints();
});
document.getElementById("sort-complaints").addEventListener("change", (e) => {
  ui.complaintSort = e.target.value;
  renderComplaints();
});

document.getElementById("graph-search").addEventListener("input", (e) => {
  ui.graphSearch = e.target.value;
  drawGraph(ui.network, ui.graphSearch);
});
document.getElementById("graph-zoom-in").addEventListener("click", () => {
  ui.graphZoom = Math.min(2.4, ui.graphZoom + 0.25);
  drawGraph(ui.network, ui.graphSearch);
});
document.getElementById("graph-zoom-out").addEventListener("click", () => {
  ui.graphZoom = Math.max(0.8, ui.graphZoom - 0.25);
  drawGraph(ui.network, ui.graphSearch);
});
document.getElementById("graph-zoom-reset").addEventListener("click", () => {
  ui.graphZoom = 1;
  ui.network = null;
  ui.graphSearch = "";
  document.getElementById("graph-search").value = "";
  renderNetwork();
});

const graphSvg = document.getElementById("graph");
const graphTooltip = document.getElementById("graph-tooltip");
graphSvg.addEventListener("mousemove", (event) => {
  const group = event.target.closest("[data-nid]");
  if (!group) {
    graphTooltip.hidden = true;
    return;
  }
  const node = state.graph.nodes.find((item) => item.id === group.dataset.nid);
  if (!node) return;
  const rect = graphSvg.getBoundingClientRect();
  graphTooltip.innerHTML = node.kind === "complaint"
    ? `<strong>${esc(node.id)}</strong><br>Theme: ${esc(node.theme || "unlinked")}<br>Click to inspect case`
    : `<strong>${esc(kindLabel(node.kind))}: ${esc(node.label)}</strong><br>${node.degree} complaint(s)${node.cross_campaign ? " · Bridge" : ""}<br>Click to run lookup`;
  graphTooltip.style.left = `${Math.min(rect.width - 210, event.clientX - rect.left + 12)}px`;
  graphTooltip.style.top = `${Math.max(8, event.clientY - rect.top - 10)}px`;
  graphTooltip.hidden = false;
});
graphSvg.addEventListener("mouseleave", () => {
  graphTooltip.hidden = true;
});
graphSvg.addEventListener("click", (event) => {
  const group = event.target.closest("[data-nid]");
  if (!group) return;
  const node = state.graph.nodes.find((item) => item.id === group.dataset.nid);
  if (!node) return;
  if (node.kind === "complaint") {
    const row = state.complaints.find((item) => item.id === node.id);
    if (row) openDrawer(row.id, complaintHtml(row));
    return;
  }
  lookupValue(node.label).catch((error) => setStatus(error.message, true));
});

document.body.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  const viewTrigger = event.target.closest("[data-view]");
  const lookupTrigger = event.target.closest("[data-lookup], [data-lookup-btn], [data-try-lookup]");
  const row = event.target.closest("tr[data-complaint], [data-inspect-complaint]");
  const quickRisk = event.target.closest("[data-quick-risk]");

  try {
    if (button && button.dataset.sample) {
      document.getElementById("complaint-text").value = SAMPLES[button.dataset.sample] || "";
      updateLivePreview();
      return;
    }
    if (button && button.dataset.copyText) {
      await navigator.clipboard?.writeText(button.dataset.copyText);
      setStatus(`Copied ${button.dataset.copyText} to clipboard.`);
      return;
    }
    if (button && button.dataset.reportIdentifier) {
      const idVal = button.dataset.reportIdentifier;
      document.getElementById("complaint-text").value =
        `I experienced a suspected scam involving ${idVal}. Please review this incident for Rs `;
      updateLivePreview();
      show("complaints");
      document.getElementById("complaint-text").focus();
      return;
    }
    if (button && button.dataset.stage !== undefined) {
      ui.campaignStage = button.dataset.stage;
      renderCampaigns();
      return;
    }
    if (button && button.dataset.reportFilter) {
      ui.reportFilter = button.dataset.reportFilter;
      renderReports();
      return;
    }
    if (button && button.dataset.quickNote) {
      const input = document.querySelector(`[data-note="${button.dataset.quickNote}"]`);
      if (input) input.value = button.dataset.noteText;
      return;
    }
    if (quickRisk) {
      ui.filterRisk = quickRisk.dataset.quickRisk;
      document.getElementById("filter-risk").value = ui.filterRisk;
      show("complaints");
      renderComplaints();
      return;
    }
    if (viewTrigger && !button?.dataset?.network && !button?.dataset?.filter) {
      show(viewTrigger.dataset.view);
      return;
    }
    if (button && button.dataset.network !== undefined) {
      const targetNet = button.dataset.network || null;
      ui.network = ui.network === targetNet ? null : targetNet;
      show("network");
      renderNetwork();
      return;
    }
    if (button && button.dataset.filter) {
      ui.filterCampaign = button.dataset.filter;
      document.getElementById("filter-campaign").value = ui.filterCampaign;
      show("complaints");
      renderComplaints();
      return;
    }
    if (button && button.id === "clear-filter") {
      ui.filterCampaign = "";
      ui.filterRisk = "";
      ui.filterLang = "";
      ui.complaintSearch = "";
      document.getElementById("filter-campaign").value = "";
      document.getElementById("filter-risk").value = "";
      document.getElementById("filter-lang").value = "";
      document.getElementById("complaint-search").value = "";
      renderComplaints();
      return;
    }
    if (lookupTrigger) {
      const val = lookupTrigger.dataset.lookup || lookupTrigger.dataset.lookupBtn || lookupTrigger.dataset.tryLookup;
      if (val) {
        await lookupValue(val);
        return;
      }
    }
    if (row) {
      const cid = row.dataset.complaint || row.dataset.inspectComplaint;
      const complaint = state.complaints.find((item) => item.id === cid);
      if (complaint) openDrawer(complaint.id, complaintHtml(complaint));
      return;
    }
    if (button && button.dataset.openReport) {
      const result = await api("/api/reports", {
        method: "POST",
        body: JSON.stringify({ complaint_id: button.dataset.openReport }),
      });
      await refresh();
      render();
      if (isAdmin()) {
        show("reports");
        setStatus(`${result.id} opened in the Verification Queue.`);
      } else {
        closeDrawer();
        show("complaints");
        setStatus(`${result.id} submitted for analyst verification.`);
      }
      return;
    }
    if (button && button.dataset.decide) {
      const note = document.querySelector(`[data-note="${button.dataset.decide}"]`).value;
      await api(`/api/reports/${button.dataset.decide}/decision`, {
        method: "POST",
        body: JSON.stringify({ status: button.dataset.status, note }),
      });
      await refresh();
      render();
      show("reports");
      setStatus(`${button.dataset.decide} marked ${button.dataset.status.replace("_", " ")}.`);
      return;
    }
    if (button && button.dataset.step) {
      const [reportId, stepId] = button.dataset.step.split(":");
      const note = document.querySelector(`[data-step-note="${button.dataset.step}"]`).value;
      await api(`/api/reports/${reportId}/victim`, {
        method: "POST",
        body: JSON.stringify({ step_id: stepId, done: button.dataset.done === "true", note }),
      });
      await refresh();
      render();
      show("victim");
      setStatus(`Step "${stepId}" updated on ${reportId}.`);
    }
  } catch (error) {
    setStatus(error.message, true);
  }
});

document.getElementById("complaint-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("");
  try {
    const created = await api("/api/complaints", {
      method: "POST",
      body: JSON.stringify({
        text: document.getElementById("complaint-text").value,
        date: document.getElementById("complaint-date").value,
        auto_report: document.getElementById("auto-report-check").checked,
      }),
    });
    document.getElementById("complaint-text").value = "";
    updateLivePreview();
    await refresh();
    render();
    show("complaints");
    openDrawer(created.id, complaintHtml(created));
    setStatus(`${created.id} analyzed and linked to ${created.campaign_theme || "standalone"} intelligence.`);
  } catch (error) {
    setStatus(error.message, true);
  }
});

document.getElementById("lookup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await lookupValue(document.getElementById("lookup-input").value);
    setStatus("");
  } catch (error) {
    setStatus(error.message, true);
  }
});

document.getElementById("drawer-close").addEventListener("click", closeDrawer);

document.getElementById("reset-workspace").addEventListener("click", async () => {
  if (!window.confirm("Restore the workspace to the baseline case repository?")) return;
  try {
    await api("/api/reset", { method: "POST", body: "{}" });
    ui.filterCampaign = "";
    ui.filterRisk = "";
    ui.filterLang = "";
    ui.network = null;
    closeDrawer();
    await refresh();
    render();
    setStatus("Baseline case repository restored.");
  } catch (error) {
    setStatus(error.message, true);
  }
});

window.addEventListener("hashchange", () => {
  if (auth.user) show(location.hash.slice(1));
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeDrawer();
  if (event.key === "Enter" && document.activeElement?.matches("tr[data-complaint], tr[data-lookup]")) {
    document.activeElement.click();
  }
});

/* Live ticking clock next to operational date */
function tickClock() {
  const el = document.getElementById("live-time");
  if (!el) return;
  el.textContent = new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
}
tickClock();
setInterval(tickClock, 1000);

initSession();
