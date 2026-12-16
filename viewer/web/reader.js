"use strict";

/* The reader. One page index drives both panes: the left is the page image with
   each record's own anchor boxes drawn over it, the right is the page rebuilt from
   its stored lines with the decided records written in. Nothing here re-breaks a
   line, and nothing here matches words by their text — every mark comes from the
   geometry the record was anchored to. */

const state = { page: 1, pages: 0, records: new Map(), selected: null };

const $ = (id) => document.getElementById(id);

async function api(path) {
  const response = await fetch(path);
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
  $("record").hidden = true;

  drawLeft(payload);
  drawRight(payload);
  drawTally(payload);
  drawWarn(payload);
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

document.addEventListener("click", (event) => {
  const hit = event.target.closest("[data-id]");
  if (!hit) return;
  showRecord(hit.dataset.id);
});

function showRecord(id) {
  const record = state.records.get(id);
  const box = $("record");
  if (!record || state.selected === id) {
    state.selected = null;
    box.hidden = true;
    document.querySelectorAll(".selected").forEach((el) => el.classList.remove("selected"));
    return;
  }
  state.selected = id;
  box.hidden = false;
  const change =
    record.kind === "query"
      ? `asks about <span class="q">${escape(record.original || "the page as a whole")}</span>`
      : record.kind === "delete"
        ? `delete <span class="old">${escape(record.original)}</span>`
        : record.kind === "insert"
          ? `insert <span class="new">${escape(record.replacement)}</span> ${escape(record.side || "after")} <span class="old">${escape(record.original)}</span>`
          : `<span class="old">${escape(record.original)}</span> → <span class="new">${escape(record.replacement)}</span>`;
  box.innerHTML =
    `<b>${escape(record.id)}</b> · page ${state.page} · ${escape(record.kind)} · ` +
    `${escape(record.status)} · ${escape(record.category)}<div>${change}</div>` +
    `<div class="why">${escape(record.reason)}</div>`;
  document.querySelectorAll(".selected").forEach((el) => el.classList.remove("selected"));
  document.querySelectorAll(`[data-id="${id}"]`).forEach((el) => el.classList.add("selected"));
}

/* ----------------------------------------------------------------- chrome */

$("prev").addEventListener("click", () => setPage(state.page - 1));
$("next").addEventListener("click", () => setPage(state.page + 1));
$("page-no").addEventListener("change", () => setPage(Number($("page-no").value) || 1));

document.addEventListener("keydown", (event) => {
  if (event.target.tagName === "INPUT" || event.target.tagName === "TEXTAREA") return;
  if (event.key === "ArrowLeft") setPage(state.page - 1);
  if (event.key === "ArrowRight") setPage(state.page + 1);
});

boot().catch((error) => {
  const toast = $("toast");
  toast.hidden = false;
  toast.textContent = error.message;
});
