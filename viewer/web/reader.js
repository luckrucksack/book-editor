"use strict";

/* The reader. One page index drives both panes: the left is the page image with
   each record's own anchor boxes drawn over it, the right is the page rebuilt from
   its stored lines with the decided records written in. Nothing here re-breaks a
   line, and nothing here matches words by their text — every mark comes from the
   geometry the record was anchored to.

   The decisions live in one place, the footer, and every record on the page has a
   row there carrying its state and its three acts. A mark tapped in either pane
   jumps to its row, so reading a page and deciding what is on it are the same
   motion. Every act goes through POST /api/changes/<id>/status and the page is then
   re-read from the store, so what is on screen after a decision is what the store
   holds and not what the browser hoped. */

const state = { page: 1, pages: 0, records: new Map(), selected: null };

const $ = (id) => document.getElementById(id);

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({ message: response.statusText }));
  if (!response.ok) throw new Error(body.message || `HTTP ${response.status}`);
  return body;
}

function escape(text) {
  return String(text ?? "").replace(/[&<>"]/g, (ch) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
}

function describe(record) {
  if (!record) return "";
  const what =
    record.kind === "query"
      ? `asks about ${record.original || "the whole page"}`
      : record.kind === "delete"
        ? `delete ${record.original}`
        : record.kind === "insert"
          ? `insert ${record.replacement}`
          : `${record.original} → ${record.replacement}`;
  return `${record.id} ${record.status} ${record.kind}: ${what} — ${record.reason}`;
}

function changeLine(record) {
  if (record.kind === "query") {
    return `asks about <span class="q">${escape(record.original || "the whole page")}</span>`;
  }
  if (record.kind === "delete") {
    return `delete <span class="old">${escape(record.original)}</span>`;
  }
  if (record.kind === "insert") {
    return `insert <span class="new">${escape(record.replacement)}</span> ` +
           `${escape(record.side || "after")} <span class="old">${escape(record.original)}</span>`;
  }
  return `<span class="old">${escape(record.original)}</span> → ` +
         `<span class="new">${escape(record.replacement)}</span>`;
}

/* ------------------------------------------------------------------- boot */

async function boot() {
  const info = await api("/api/book");
  state.pages = info.pages;
  $("book-name").textContent = info.source.split("/").pop();
  $("page-total").textContent = `/ ${info.pages}`;
  await setPage(1);
}

async function setPage(number) {
  const total = state.pages || 1;
  number = Math.min(Math.max(1, number), total);
  state.page = number;
  $("page-no").value = number;

  const payload = await api(`/api/reader/${number}`);
  state.records = new Map(payload.records.map((r) => [r.id, r]));
  state.selected = null;

  drawLeft(payload);
  drawRight(payload);
  drawTally(payload);
  drawWarn(payload);
  drawDecisions(payload);
}

/* ------------------------------------------------- the left pane: the page */

function drawLeft(payload) {
  const [width, height] = payload.size_pt;
  const image = $("page-img");
  image.src = payload.image;
  image.alt = `page ${payload.page} as printed`;
  $("sheet").style.aspectRatio = `${width} / ${height}`;

  const overlay = $("overlay");
  overlay.innerHTML = "";
  const fragment = document.createDocumentFragment();

  for (const record of payload.records) {
    if (record.page_level) {
      // A record anchored to the page itself points at no words, so it gets the
      // page's edge rather than a fill over words it does not name.
      const edge = document.createElement("div");
      edge.className = `mark page-level ${record.status}`;
      edge.dataset.id = record.id;
      edge.title = describe(record);
      fragment.appendChild(edge);
      continue;
    }
    for (const box of record.boxes) {
      const mark = document.createElement("div");
      mark.className = `mark ${record.status} k-${record.kind}`;
      mark.dataset.id = record.id;
      mark.title = describe(record);
      mark.style.left = `${(box[0] / width) * 100}%`;
      mark.style.top = `${(box[1] / height) * 100}%`;
      mark.style.width = `${((box[2] - box[0]) / width) * 100}%`;
      mark.style.height = `${((box[3] - box[1]) / height) * 100}%`;
      fragment.appendChild(mark);
    }
  }
  overlay.appendChild(fragment);
}

/* ------------------------------------- the right pane: the rebuilt page */

function drawRight(payload) {
  const rows = payload.lines.map((line) => {
    const cls = line.code ? "ln code" : "ln";
    return `<div class="${cls}">${line.words.map(token).join(" ")}</div>`;
  });
  $("text").innerHTML = rows.join("");
}

function token(word) {
  const body = escape(word.text);
  if (!word.changes.length) return body;
  const id = word.changes[0];
  const record = state.records.get(id);
  const status = record ? record.status : "proposed";
  const kind = record ? record.kind : "";
  const cls = ["w", "chg", `st-${status}`, `k-${kind}`].join(" ");
  return `<span class="${cls}" data-id="${escape(id)}" title="${escape(describe(record))}">${body}</span>`;
}

/* ------------------------------------------------------------ the margins */

function drawTally(payload) {
  const counts = payload.counts || {};
  $("tally").textContent =
    `${counts.proposed || 0} proposed · ${counts.accepted || 0} accepted · ${counts.rejected || 0} rejected`;
}

function drawWarn(payload) {
  const parts = [];
  if (payload.unplaced.length) {
    parts.push(`${payload.unplaced.length} record(s) point at no word on this page: ${payload.unplaced.join(", ")}`);
  }
  if (payload.crossing.length) {
    parts.push(`${payload.crossing.length} accepted record(s) run past the end of their line, so their words are marked and not rewritten: ${payload.crossing.join(", ")}`);
  }
  $("warn").textContent = parts.join(" · ");
}

/* ------------------------------------------------------- the decisions */

const ACTS = [["accepted", "Accept"], ["rejected", "Reject"], ["proposed", "Reopen"]];

function drawDecisions(payload) {
  $("decisions-count").textContent = payload.records.length;
  $("decisions-body").innerHTML = payload.records.length
    ? payload.records.map(decisionRow).join("")
    : '<p class="none">No change is recorded against this page.</p>';
}

function decisionRow(record) {
  const acts = ACTS.map(([status, label]) => {
    const current = record.status === status;
    return `<button class="act${current ? " on" : ""}" data-id="${escape(record.id)}" ` +
           `data-act="${status}"${current ? " disabled" : ""}>${label}</button>`;
  }).join("");
  return `<div class="decision ${record.status}" data-id="${escape(record.id)}">
    <div class="what">
      <span class="badge ${record.status}">${escape(record.status)}</span>
      <b>${escape(record.id)}</b> · ${escape(record.kind)} · ${escape(record.category)}
      <div class="change">${changeLine(record)}</div>
      <div class="why">${escape(record.reason)}</div>
    </div>
    <div class="acts">${acts}</div>
  </div>`;
}

function openDecisions(open) {
  $("decisions-body").hidden = !open;
  $("decisions-head").setAttribute("aria-expanded", String(open));
  $("decisions-chev").innerHTML = open ? "&darr;" : "&rsaquo;";
}

async function decide(id, status) {
  try {
    await api(`/api/changes/${id}/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
  } catch (error) {
    // The store refused, so nothing changed. Say why, rather than leaving the
    // reader looking at a button that appeared to do nothing at all.
    showToast(error.message);
    return;
  }
  await setPage(state.page);
  openDecisions(true);
  selectRecord(id);
}

function selectRecord(id) {
  if (!state.records.has(id)) return;
  state.selected = state.selected === id ? null : id;
  document.querySelectorAll(".selected").forEach((el) => el.classList.remove("selected"));
  if (!state.selected) return;
  openDecisions(true);
  const row = document.querySelector(`.decision[data-id="${id}"]`);
  if (row) {
    row.classList.add("selected");
    row.scrollIntoView({ block: "nearest" });
  }
  document.querySelectorAll(`#overlay .mark[data-id="${id}"], #text .w[data-id="${id}"]`)
    .forEach((el) => el.classList.add("selected"));
}

function showToast(message) {
  const toast = $("toast");
  toast.hidden = false;
  toast.textContent = message;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => { toast.hidden = true; }, 6000);
}

/* ----------------------------------------------------------------- chrome */

document.addEventListener("click", (event) => {
  if (event.target.closest("button[data-act]")) return;
  const hit = event.target.closest("[data-id]");
  if (hit) selectRecord(hit.dataset.id);
});

$("decisions-head").addEventListener("click", () => openDecisions($("decisions-body").hidden));

$("decisions-body").addEventListener("click", (event) => {
  const hit = event.target.closest("button[data-act]");
  if (hit) decide(hit.dataset.id, hit.dataset.act);
});

$("prev").addEventListener("click", () => setPage(state.page - 1));
$("next").addEventListener("click", () => setPage(state.page + 1));
$("page-no").addEventListener("change", () => setPage(Number($("page-no").value) || 1));

document.addEventListener("keydown", (event) => {
  if (event.target.tagName === "INPUT" || event.target.tagName === "TEXTAREA") return;
  if (event.key === "ArrowLeft") setPage(state.page - 1);
  if (event.key === "ArrowRight") setPage(state.page + 1);
});

boot().catch((error) => showToast(error.message));
