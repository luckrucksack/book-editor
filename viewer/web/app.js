"use strict";

const state = {
  book: null,
  changes: [],
  categories: [],
  page: 1,
  geometry: new Map(),
  words: [],
  selected: null,
};

const $ = (id) => document.getElementById(id);

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({ message: response.statusText }));
  if (!response.ok) {
    const error = new Error(body.message || `HTTP ${response.status}`);
    error.kind = body.error;
    throw error;
  }
  return body;
}

function toast(message, bad) {
  const el = document.createElement("div");
  el.className = "toast" + (bad ? " bad" : "");
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), bad ? 7000 : 3200);
}

/* ---------------------------------------------------------------- loading */

async function boot() {
  const info = await api("/api/book");
  state.book = info;
  for (const g of info.geometry) state.geometry.set(g.page, g);
  $("book-name").textContent = info.source.split("/").pop();
  $("book-meta").textContent =
    `${info.pages} pages · ${info.dpi} dpi · ${info.sha256.slice(0, 12)}`;
  $("page-total").textContent = `/ ${info.pages}`;
  $("page-no").max = info.pages;

  const pageOptions = ['<option value="">all pages</option>'];
  for (let n = 1; n <= info.pages; n++) pageOptions.push(`<option value="${n}">page ${n}</option>`);
  $("f-page").innerHTML = pageOptions.join("");

  const changes = await api("/api/changes");
  state.changes = changes.changes;
  state.categories = changes.categories;
  $("f-category").innerHTML =
    '<option value="">all categories</option>' +
    changes.categories.map((c) => `<option value="${c}">${c}</option>`).join("");
  $("p-category").innerHTML = changes.categories
    .map((c) => `<option value="${c}">${c}</option>`)
    .join("");

  await setPage(1);
  renderChanges();
  renderTally();
}

async function setPage(number) {
  const total = state.book.pages;
  number = Math.min(Math.max(1, number), total);
  state.page = number;
  $("page-no").value = number;
  const geometry = state.geometry.get(number);

  const image = $("page-img");
  image.src = `/api/pages/${number}.png`;
  image.alt = `page ${number}`;
  await image.decode().catch(() => {});

  const words = await api(`/api/pages/${number}/words`);
  state.words = words.words;

  const page = $("page");
  page.style.aspectRatio = `${geometry.width} / ${geometry.height}`;
  image.style.width = "100%";
  drawWords();
  drawMarks();
  renderChanges();
}

/* ------------------------------------------------------------- page canvas */

function drawWords() {
  const geometry = state.geometry.get(state.page);
  const layer = $("layer");
  layer.innerHTML = "";
  const fragment = document.createDocumentFragment();
  for (const word of state.words) {
    const box = document.createElement("div");
    box.className = "word";
    box.title = word.text;
    box.dataset.text = word.text;
    place(box, word, geometry);
    box.addEventListener("click", () => openPropose({ original: word.text }));
    fragment.appendChild(box);
  }
  layer.appendChild(fragment);
}

function place(el, box, geometry) {
  el.style.left = `${(box.x0 / geometry.width) * 100}%`;
  el.style.top = `${(box.y0 / geometry.height) * 100}%`;
  el.style.width = `${((box.x1 - box.x0) / geometry.width) * 100}%`;
  el.style.height = `${((box.y1 - box.y0) / geometry.height) * 100}%`;
}

function drawMarks() {
  const geometry = state.geometry.get(state.page);
  const layer = $("layer");
  for (const change of state.changes.filter((c) => c.page === state.page)) {
    const anchor = change.anchor;
    const mark = document.createElement("div");
    mark.className = `mark ${change.kind} ${change.status}`;
    if (change.id === state.selected) mark.classList.add("selected");
    place(mark, { x0: anchor.rect[0], y0: anchor.rect[1], x1: anchor.rect[2], y1: anchor.rect[3] }, geometry);
    layer.appendChild(mark);

    const bubble = document.createElement("div");
    bubble.className = `bubble ${change.status}`;
    const parts = [];
    if (change.kind === "delete") parts.push(`<span class="del">${escape(change.original)}</span> delete`);
    else if (change.kind === "insert") parts.push(`insert <b>${escape(change.replacement)}</b>`);
    else parts.push(`<span class="del">${escape(change.original)}</span> → <b>${escape(change.replacement)}</b>`);
    bubble.innerHTML = parts.join(" ") + `<div style="color:var(--dim)">${escape(change.reason)}</div>`;
    bubble.style.left = `${(anchor.rect[2] / geometry.width) * 100}%`;
    bubble.style.top = `${(anchor.rect[1] / geometry.height) * 100}%`;
    bubble.addEventListener("click", () => select(change.id));
    layer.appendChild(bubble);
  }
}

function escape(text) {
  return String(text ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
}

/* -------------------------------------------------------------- side panel */

function renderTally() {
  const counts = { proposed: 0, accepted: 0, rejected: 0 };
  for (const change of state.changes) counts[change.status]++;
  $("tally").innerHTML =
    `<b>${counts.proposed}</b> proposed · <b>${counts.accepted}</b> accepted · ` +
    `<b>${counts.rejected}</b> rejected`;
}

function visibleChanges() {
  const page = $("f-page").value;
  const category = $("f-category").value;
  const status = $("f-status").value;
  return state.changes
    .filter((c) => (!page || c.page === Number(page)))
    .filter((c) => (!category || c.category === category))
    .filter((c) => (!status || c.status === status))
    .sort((a, b) => a.page - b.page || a.id.localeCompare(b.id));
}

function renderChanges() {
  const list = $("change-list");
  const rows = visibleChanges();
  if (!rows.length) {
    list.innerHTML = '<p class="empty">No changes match. Click a word on the page to propose one.</p>';
    return;
  }
  list.innerHTML = rows
    .map((change) => {
      const quote =
        change.kind === "query"
          ? `ask about <span class="quote">${change.original ? escape(change.original) : "the page as a whole"}</span>`
          : change.kind === "insert"
            ? `insert <span class="new">${escape(change.replacement)}</span> ${change.anchor.side} <span class="quote">${escape(change.original)}</span>`
            : `<span class="old">${escape(change.original)}</span> → ` +
              (change.kind === "delete" ? "<em>deleted</em>" : `<span class="new">${escape(change.replacement)}</span>`);
      return `<div class="change${change.id === state.selected ? " selected" : ""}" data-id="${change.id}">
        <div class="row">
          <span class="tag">page ${change.page}</span>
          <span class="tag ${change.status}">${change.status}</span>
          <span class="tag">${change.category}</span>
          <span class="tag">${change.id}</span>
        </div>
        <div class="quote">${quote}</div>
        <div class="why">${escape(change.reason)}</div>
        <div class="acts">
          <button class="small" data-act="accepted" ${change.status === "accepted" ? "disabled" : ""}>Accept</button>
          <button class="small" data-act="rejected" ${change.status === "rejected" ? "disabled" : ""}>Reject</button>
          <button class="small" data-act="proposed" ${change.status === "proposed" ? "disabled" : ""}>Reopen</button>
          <button class="small" data-act="goto">Show</button>
        </div>
      </div>`;
    })
    .join("");
}

$("change-list").addEventListener("click", async (event) => {
  const card = event.target.closest(".change");
  if (!card) return;
  const id = card.dataset.id;
  const action = event.target.dataset.act;
  if (!action) return select(id);
  if (action === "goto") {
    const change = state.changes.find((c) => c.id === id);
    await setPage(change.page);
    return select(id);
  }
  try {
    const result = await api(`/api/changes/${id}/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: action }),
    });
    const index = state.changes.findIndex((c) => c.id === id);
    state.changes[index] = result.change;
    renderChanges();
    renderTally();
    drawMarks();
    renderDraft();
  } catch (error) {
    toast(error.message, true);
  }
});

function select(id) {
  state.selected = state.selected === id ? null : id;
  renderChanges();
  drawMarks();
  const change = state.changes.find((c) => c.id === id);
  if (change && change.page !== state.page) setPage(change.page);
}

/* ---------------------------------------------------------------- proposing */

function openPropose(prefill) {
  const form = $("propose-form");
  form.reset();
  $("p-original").value = prefill.original || "";
  $("p-replacement").value = prefill.replacement || "";
  $("p-reason").value = prefill.reason || "";
  $("p-category").value = prefill.category || state.categories[0];
  $("p-kind").value = prefill.kind || "replace";
  $("p-note").textContent =
    `Anchoring happens against page ${state.page}'s own words, read from the PDF. ` +
    `A span that is not on the page is refused.`;
  $("p-note").className = "note";
  syncKindFields();
  $("propose").showModal();
  $("p-original").focus();
}

function syncKindFields() {
  const kind = $("p-kind").value;
  $("p-replacement").disabled = kind === "query";
  $("p-side").disabled = kind !== "insert";
  $("p-note").textContent =
    kind === "query"
      ? `A query asks and edits nothing. Leave the text empty to ask about page ${state.page} as a whole.`
      : `Anchoring happens against page ${state.page}'s own words, read from the PDF. ` +
        `A span that is not on the page is refused.`;
  $("p-note").className = "note";
}

$("p-kind").addEventListener("change", syncKindFields);

$("p-submit").addEventListener("click", async (event) => {
  event.preventDefault();
  const payload = {
    page: state.page,
    kind: $("p-kind").value,
    category: $("p-category").value,
    original: $("p-original").value,
    replacement: $("p-replacement").value,
    occurrence: Number($("p-occurrence").value || 1),
    side: $("p-side").value,
    reason: $("p-reason").value,
  };
  try {
    const result = await api("/api/changes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    state.changes.push(result.change);
    $("propose").close();
    state.selected = result.change.id;
    renderChanges();
    renderTally();
    drawMarks();
    toast(`Recorded ${result.change.id}`);
  } catch (error) {
    $("p-note").textContent = error.message;
    $("p-note").className = "note bad";
  }
});

/* -------------------------------------------------------------- style sheet */

async function renderSheet() {
  const sheet = await api("/api/stylesheet");
  const rows = sheet.entries
    .map(
      (e) => `<tr>
        <td>${escape(e.term)}</td>
        <td>${escape(e.treatment)}</td>
        <td>${escape(e.rejected)}</td>
        <td>${escape(e.reason)}<div class="where">${escape(e.source || "")}</div></td>
        <td>${escape(e.date)}</td>
      </tr>`
    )
    .join("");
  const entry = (f) => `<div class="finding">
        <div><b>page ${f.page}</b> uses <span class="where">${escape(f.rejected)}</span>, sheet says <span class="where">${escape(f.treatment)}</span>${
          f.identifier ? " — this one is inside a Perl variable, not the word" : ""
        }</div>
        <div class="where">…${escape(f.excerpt)}…</div>
      </div>`;
  const prose = sheet.findings.filter((f) => !f.identifier);
  const code = sheet.findings.filter((f) => f.identifier);
  $("sheet-body").innerHTML = `
    <table class="sheet">
      <thead><tr><th>term</th><th>written as</th><th>not</th><th>why</th><th>since</th></tr></thead>
      <tbody>${rows || '<tr><td colspan="5" class="empty">No decisions yet. Accepting a consistency change files one.</td></tr>'}</tbody>
    </table>
    <h4 style="margin:1rem 0 .3rem;font-size:.85rem;color:var(--dim)">Disagreements in the text (${prose.length})</h4>
    ${prose.map(entry).join("") || '<p class="empty">None.</p>'}
    <h4 style="margin:1rem 0 .3rem;font-size:.85rem;color:var(--dim)">Matches inside Perl variables (${code.length})</h4>
    ${code.map(entry).join("") || '<p class="empty">None.</p>'}`;
}

$("sync-sheet").addEventListener("click", async () => {
  const result = await api("/api/stylesheet/sync", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: "{}",
  });
  toast(`Filed ${result.added.length} decision(s)`);
  renderSheet();
});

/* -------------------------------------------------------------------- draft */

async function renderDraft() {
  const draft = await api("/api/draft");
  $("draft-banner").innerHTML = `<div class="banner${draft.final ? " final" : ""}">${escape(draft.banner)}</div>`;
}

$("preview-draft").addEventListener("click", async () => {
  const draft = await api("/api/draft");
  $("draft-out").innerHTML = `<pre class="out">${escape(draft.preview)}</pre>`;
});

async function writeDraft(final) {
  try {
    const written = await api("/api/draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ final }),
    });
    $("draft-out").innerHTML = `
      <div class="banner${written.final ? " final" : ""}">${written.final ? "Final draft written" : "Draft written (not final)"}</div>
      <pre class="out">${escape(written.markdown)}\n${escape(written.html)}\n${escape(written.changelog)}</pre>`;
    toast(written.final ? "Final draft written" : "Draft written");
  } catch (error) {
    $("draft-out").innerHTML = `<div class="banner">${escape(error.message)}</div>`;
    toast(error.message, true);
  }
}

$("write-draft").addEventListener("click", () => writeDraft(false));
$("write-final").addEventListener("click", () => writeDraft(true));

/* -------------------------------------------------------------------- chrome */

$("prev").addEventListener("click", () => setPage(state.page - 1));
$("next").addEventListener("click", () => setPage(state.page + 1));
$("page-no").addEventListener("change", () => setPage(Number($("page-no").value) || 1));
$("new-change").addEventListener("click", () => openPropose({}));
for (const id of ["f-page", "f-category", "f-status"]) $(id).addEventListener("change", renderChanges);

document.querySelectorAll(".tabs button").forEach((button) => {
  button.addEventListener("click", async () => {
    document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("on", b === button));
    document.querySelectorAll(".tab").forEach((tab) => tab.classList.toggle("on", tab.id === `tab-${button.dataset.tab}`));
    if (button.dataset.tab === "style") await renderSheet();
    if (button.dataset.tab === "draft") await renderDraft();
  });
});

document.addEventListener("keydown", (event) => {
  if (event.target.tagName === "INPUT" || event.target.tagName === "TEXTAREA") return;
  if (event.key === "ArrowLeft") setPage(state.page - 1);
  if (event.key === "ArrowRight") setPage(state.page + 1);
});

boot().catch((error) => toast(error.message, true));
