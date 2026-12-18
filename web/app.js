const state = { items: [], filtered: [], selected: null, filter: "all", priorityFirst: false, approved: new Set() };
const $ = (selector) => document.querySelector(selector);

const escapeHtml = (value = "") => value.replace(/[&<>'"]/g, (char) => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[char]));
const initials = (subject) => subject.split(/\s+/).filter(Boolean).slice(0,2).map(word => word[0]).join("").toUpperCase();
const formatTime = (value) => new Intl.DateTimeFormat("en-IN", {hour:"2-digit", minute:"2-digit", hour12:true}).format(new Date(value));
const label = (value) => value.replaceAll("_", " ");

function toast(message) {
  const el = $("#toast"); el.textContent = message; el.classList.add("show");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove("show"), 1800);
}

function updateMetrics() {
  const ready = state.items.filter(item => item.decision === "ready_to_send").length;
  const review = state.items.length - ready;
  $("#totalMetric").textContent = state.items.length;
  $("#readyMetric").textContent = ready;
  $("#reviewMetric").textContent = review;
  $("#allTab").textContent = state.items.length;
  $("#readyTab").textContent = ready;
  $("#reviewTab").textContent = review;
  $("#navCount").textContent = state.items.length;
  $("#approvedCount").textContent = state.approved.size;
}

function applyFilters() {
  const query = $("#search").value.trim().toLowerCase();
  state.filtered = state.items.filter(item => {
    const inTab = state.filter === "all" || item.decision === state.filter;
    const inSearch = !query || `${item.subject} ${item.ticket || ""} ${item.category}`.toLowerCase().includes(query);
    return inTab && inSearch;
  });
  if (state.priorityFirst) {
    const weight = {urgent: 0, high: 1, normal: 2};
    state.filtered.sort((a,b) => weight[a.priority] - weight[b.priority]);
  }
  renderList();
}

function renderList() {
  const list = $("#messageList");
  if (!state.filtered.length) { list.innerHTML = '<div class="empty-state"><p>No messages match this view.</p></div>'; return; }
  list.innerHTML = state.filtered.map(item => `
    <button class="message-row ${state.selected?.id === item.id ? "active" : ""}" data-id="${item.id}">
      <span class="row-avatar">${escapeHtml(initials(item.subject))}</span>
      <span class="row-main"><strong>${escapeHtml(item.subject)}</strong><p>${escapeHtml(item.body)}</p></span>
      <span class="row-meta"><time>${formatTime(item.received)}</time><span class="pill ${item.priority === "urgent" ? "urgent" : item.decision}">${item.priority === "urgent" ? "urgent" : label(item.decision)}</span></span>
    </button>`).join("");
  list.querySelectorAll(".message-row").forEach(row => row.addEventListener("click", () => selectMessage(row.dataset.id)));
}

function selectMessage(id) {
  state.selected = state.items.find(item => item.id === id);
  renderList(); renderDetail();
}

function evidenceMarkup(item) {
  if (!item.evidence) return '<p class="customer-copy">No matching record in the supplied service-ticket export.</p>';
  const e = item.evidence;
  return `<div class="evidence"><div><small>Ticket</small><strong>${escapeHtml(e.ticket)}</strong></div><div><small>Status</small><strong>${label(e.status)}</strong></div><div><small>Visit</small><strong>${escapeHtml(e.visit_date || "Not set")}</strong></div></div>`;
}

function renderDetail() {
  const item = state.selected;
  if (!item) return;
  const approved = state.approved.has(item.id);
  $("#detail").innerHTML = `
    <header class="detail-head"><div class="detail-head-top"><span class="pill ${item.priority === "urgent" ? "urgent" : item.decision}">${item.priority === "urgent" ? "urgent review" : label(item.decision)}</span><time>${formatTime(item.received)}</time></div><h2>${escapeHtml(item.subject)}</h2><p>${escapeHtml(item.ticket || "No ticket matched")} · ${escapeHtml(label(item.category))} · ${Math.round(item.confidence * 100)}% routing confidence</p></header>
    <div class="detail-scroll">
      <section class="section"><div class="section-label"><span>Customer message</span>${item.risk_flags.length ? '<span>Protected data masked</span>' : ""}</div><p class="customer-copy">${escapeHtml(item.body)}</p></section>
      <section class="section"><div class="section-label"><span>Automation decision</span><span>${item.thread_messages} message${item.thread_messages === 1 ? "" : "s"} on ticket</span></div><div class="decision"><div class="decision-card"><small>Route</small><strong>${escapeHtml(label(item.decision))}</strong></div><div class="decision-card"><small>Category</small><strong>${escapeHtml(label(item.category))}</strong></div></div><p class="reason">${escapeHtml(item.reason)}</p></section>
      <section class="section"><div class="section-label"><span>Source evidence</span><span>Ticket export · 07:00</span></div>${evidenceMarkup(item)}</section>
      <section class="section"><div class="section-label"><span>Proposed reply</span><span class="draft-tag">Editable draft</span></div><div class="draft-wrap"><textarea id="draft" class="draft" aria-label="Draft reply">${escapeHtml(item.draft)}</textarea></div></section>
    </div>
    <footer class="actions"><button class="btn" id="copyBtn">Copy draft</button><div><button class="btn" id="editBtn">Needs edit</button><button class="btn primary" id="approveBtn">${approved ? "Approved ✓" : "Approve draft"}</button></div></footer>`;
  $("#copyBtn").addEventListener("click", async () => { await navigator.clipboard.writeText($("#draft").value); toast("Draft copied"); });
  $("#editBtn").addEventListener("click", () => { $("#draft").focus(); toast("Edit the draft, then approve when ready"); });
  $("#approveBtn").addEventListener("click", () => { state.approved.add(item.id); updateMetrics(); renderDetail(); toast("Marked approved — demo only, nothing sent"); });
}

document.querySelectorAll(".tab").forEach(tab => tab.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach(item => item.classList.remove("active")); tab.classList.add("active"); state.filter = tab.dataset.filter; applyFilters();
}));
$("#search").addEventListener("input", applyFilters);
$("#prioritySort").addEventListener("click", () => { state.priorityFirst = !state.priorityFirst; $("#prioritySort").textContent = state.priorityFirst ? "Priority ↓" : "Priority ↕"; applyFilters(); });

fetch("/api/reviews").then(response => {
  if (!response.ok) throw new Error(`Request failed: ${response.status}`); return response.json();
}).then(items => {
  state.items = items; updateMetrics(); applyFilters();
  const firstUrgent = items.find(item => item.priority === "urgent"); selectMessage(firstUrgent?.id || items[0]?.id);
}).catch(error => {
  $("#messageList").innerHTML = `<div class="empty-state"><h2>Could not load the queue</h2><p>${escapeHtml(error.message)}. Start with <code>python app.py</code>.</p></div>`;
});

