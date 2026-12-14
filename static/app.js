"use strict";
const $ = (id) => document.getElementById(id);
const icons = {
  file: "M6 2h8l5 5v14H5V2h1 M13 2v6h6 M8 12h8M8 16h5",
  document: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z M14 2v6h6M8 12h8M8 16h6",
  shield: "M12 2 4 5v6q0 7 8 11 8-4 8-11V5Z M9 12l2 2 4-5",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4 3q-1 .4-1 2 M12 17h.01",
  upload: "M4 15v4q0 1 1 1h14q1 0 1-1v-4 M12 15V3 M7 8l5-5 5 5",
  download: "M4 15v4q0 1 1 1h14q1 0 1-1v-4 M12 3v12 M7 10l5 5 5-5",
  down: "m6 9 6 6 6-6",
  left: "m15 6-6 6 6 6",
  right: "m9 6 6 6-6 6",
  minus: "M5 12h14",
  plus: "M5 12h14M12 5v14",
  expand: "M9 4H4v5 M15 4h5v5 M4 15v5h5 M15 20h5v-5",
  scan: "M8 3H5q-2 0-2 2v3M16 3h3q2 0 2 2v3M3 16v3q0 2 2 2h3M16 21h3q2 0 2-2v-3M7 9h10M7 13h10M7 17h6",
  stars: "M10 4c0 6 2.5 8 8 9-5.5 1-8 3-8 9-1-6-3-8-9-9 6-1 8-3 9-9ZM19 2v6M16 5h6",
  alert:
    "M10.4 4a1.85 1.85 0 0 1 3.2 0L22 18a1.82 1.82 0 0 1-1.6 2.8H3.6A1.82 1.82 0 0 1 2 18ZM12 9v5M12 17h.01",
  check: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M7.5 12l3 3 6-6",
};
const icon = (name) =>
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + icons[name] + '"/></svg>';
document.querySelectorAll("[data-icon]").forEach((e) => (e.innerHTML = icon(e.dataset.icon)));
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
const samples = [
  ["discrepancy", "Tern Print Studio.pdf", "Total mismatch"],
  ["balanced", "Tern Print Studio – revised.pdf", "Matching total"],
  ["holdout", "Wayfinding panels.pdf", "Two pages"],
  ["inline", "Pine Studio.pdf", "Inline amounts"],
];
const labels = {
  supplier: "Supplier",
  quote_id: "Quote ID",
  valid_until: "Valid until",
  subtotal: "Subtotal",
  tax: "Tax",
  total: "Printed total",
};
let file,
  local,
  ai,
  current = 1,
  zoom = 100,
  revision = 0,
  pageRequest = 0,
  previewUrl;
function error(message = "") {
  $("error").hidden = !message;
  $("error").textContent = message;
}
async function post(url, data, consent = false) {
  const headers = { "Content-Type": "application/pdf" };
  if (consent) headers["X-Review-Consent"] = "yes";
  const response = await fetch(url, { method: "POST", headers, body: data });
  if (!response.ok) throw new Error((await response.json()).error);
  return url.startsWith("/page") ? response.blob() : response.json();
}
function menu(open) {
  $("samples").hidden = !open;
  $("choose").setAttribute("aria-expanded", open);
}
$("choose").onclick = () => menu($("samples").hidden);
document.addEventListener("click", (e) => {
  if (!e.target.closest(".chooser")) menu(false);
});
for (const [key, name, description] of samples) {
  const b = el("button", name);
  b.append(el("small", description));
  b.onclick = () => load(name, key);
  $("samples").append(b);
}
async function load(name, key, upload) {
  menu(false);
  const id = ++revision;
  ++pageRequest;
  $("export").disabled = $("review").disabled = true;
  $("filename").textContent = "Reading PDF…";
  $("sample").hidden = true;
  $("fields").replaceChildren();
  $("checks").replaceChildren();
  $("suggestions").replaceChildren();
  $("status").textContent = "Reading…";
  $("status").className = "pill";
  $("paper").hidden = $("transcript").hidden = true;
  $("preview").removeAttribute("src");
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  $("transcript").replaceChildren();
  $("page").textContent = "—";
  $("prev").disabled = $("next").disabled = true;
  $("consent").close();
  error();
  file = local = ai = null;
  try {
    if (upload && upload.size > 12 * 1024 * 1024) throw new Error("Choose a PDF up to 12 MB.");
    const blob = upload || (await (await fetch("/samples/" + key + ".pdf")).blob());
    const result = await post("/extract", blob);
    if (id !== revision) return;
    file = blob;
    local = result;
    $("filename").textContent = name;
    $("sample").hidden = !key;
    $("export").disabled = $("review").disabled = false;
    showFields();
    setZoom(100);
    mode(false);
    await page(1);
  } catch (e) {
    if (id !== revision) return;
    error(e.message);
    $("filename").textContent = "Choose a sample";
    $("status").textContent = "No quote";
  }
}
function setZoom(value) {
  zoom = Math.min(220, Math.max(60, value));
  $("paper").style.width = zoom + "%";
  $("transcript").style.fontSize = zoom / 100 + "em";
  $("zoom").textContent = zoom + "%";
  $("minus").disabled = zoom <= 60;
  $("plus").disabled = zoom >= 220;
}
function mode(text) {
  $("pdf").setAttribute("aria-pressed", !text);
  $("text").setAttribute("aria-pressed", text);
  $("paper").hidden = text || !local;
  $("transcript").hidden = !text || !local;
  $("viewer").scrollTop = 0;
}
async function page(n, evidence, button) {
  if (!local || n < 1 || n > local.pages.length) return;
  const id = ++pageRequest;
  current = n;
  document.querySelectorAll(".active").forEach((e) => e.classList.remove("active"));
  button?.classList.add("active");
  $("highlight").hidden = true;
  $("page").textContent =
    n + " / " + local.pages.length + (local.pages[n - 1].method === "ocr" ? " · OCR" : "");
  $("prev").disabled = n === 1;
  $("next").disabled = n === local.pages.length;
  $("transcript").textContent = local.pages[n - 1].text || "No text found.";
  $("viewer").scrollTo(0, 0);
  $("preview").removeAttribute("src");
  try {
    const blob = await post("/page?n=" + n, file);
    if (id !== pageRequest) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(blob);
    $("preview").src = previewUrl;
    await $("preview").decode();
    if (id !== pageRequest) return;
    if (evidence) {
      mode(!evidence.box);
      if (evidence.box) {
        const mark = $("highlight");
        ["left", "top", "width", "height"].forEach(
          (prop, i) => (mark.style[prop] = evidence.box[i] * 100 + "%"),
        );
        mark.hidden = false;
        mark.scrollIntoView({ block: "nearest", inline: "nearest" });
      } else {
        const source = $("transcript").textContent;
        const pos = source.indexOf(evidence.excerpt);
        if (pos >= 0) {
          const mark = el("mark", evidence.excerpt);
          $("transcript").replaceChildren(
            source.slice(0, pos),
            mark,
            source.slice(pos + evidence.excerpt.length),
          );
          mark.scrollIntoView({ block: "nearest" });
        }
      }
      if (matchMedia("(max-width:810px)").matches) $("source").scrollIntoView({ block: "center" });
    }
  } catch (e) {
    if (id === pageRequest) {
      mode(true);
      error("Page preview unavailable. Showing extracted text.");
    }
  }
}
function citation(source) {
  const b = el("button", undefined, "cite");
  const i = el("i");
  i.innerHTML = icon("document");
  b.append(i, "p. " + source.page);
  b.title = source.excerpt;
  b.setAttribute("aria-label", "Show page " + source.page + " · " + source.excerpt);
  b.onclick = () => page(source.page, source, b);
  return b;
}
function display(key, value) {
  if (value == null) return "—";
  if (key === "valid_until")
    return new Date(value + "T00:00:00Z").toLocaleDateString("en-NZ", {
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    });
  if (["subtotal", "tax", "total"].includes(key)) {
    const prefix = local.flags.some((f) => f.code === "currency") ? "" : "$";
    return prefix + value.replace(/\B(?=(\d{3})+\.)/g, ",");
  }
  return value;
}
function notice(title, message, ok = false) {
  const div = el("div", undefined, ok ? "notice ok" : "notice");
  const i = el("i"),
    body = el("div");
  i.innerHTML = icon(ok ? "check" : "alert");
  body.append(el("strong", title), el("p", message));
  div.append(i, body);
  $("checks").append(div);
}
function showFields() {
  const { fields, flags, evidence, observed_total: printed, computed_total: sum } = local;
  $("status").className = "pill " + (flags.length ? "warn" : "ok");
  $("status").textContent = flags.length ? "Needs review" : "Checks passed";
  for (const [key, label] of Object.entries(labels)) {
    const value = key === "total" ? printed?.value : fields[key];
    const sources = evidence[key];
    const row = el("div", undefined, "row");
    const content = el("strong", display(key, value));
    if (key === "total" && fields.total === null) content.append(el("b", "Not accepted"));
    row.append(el("span", label), content);
    if (sources.length) {
      const refs = el("div", undefined, "refs");
      for (const s of sources) refs.append(citation(s));
      row.append(refs);
    }
    $("fields").append(row);
  }
  for (const flag of flags) {
    if (flag.code === "total_mismatch") {
      notice(
        "Total mismatch",
        "Subtotal + tax equals " +
          display("total", sum) +
          ", but the quote shows " +
          display("total", printed.value) +
          ". The accepted total is withheld. Confirm the amount with the supplier.",
      );
    } else {
      notice(
        {
          invalid: "Invalid format",
          conflict: "Conflicting values",
          missing: "Missing field",
          currency: "Check currency",
          adjustment: "Possible adjustment",
          unreadable: "Check source",
          payment_check: "Check payment details",
          verification_bypass: "Verify independently",
        }[flag.code] || "Review needed",
        flag.message,
      );
      if (flag.page) $("checks").lastChild.lastChild.append(citation(flag));
    }
  }
  if (fields.total !== null)
    notice(
      "Totals match",
      "Subtotal + tax equals the printed total of " + display("total", sum) + ".",
      true,
    );
}
function upload(f) {
  if (f) load(f.name, null, f);
}
$("upload").onclick = () => $("file").click();
$("file").onchange = (e) => {
  upload(e.target.files[0]);
  e.target.value = "";
};
document.ondragover = (e) => {
  e.preventDefault();
  if (e.dataTransfer.types.includes("Files")) $("drop").hidden = false;
};
$("drop").ondragleave = () => ($("drop").hidden = true);
document.ondrop = (e) => {
  e.preventDefault();
  $("drop").hidden = true;
  upload(e.dataTransfer.files[0]);
};
$("help").onclick = () => $("info").showModal();
$("pdf").onclick = () => mode(false);
$("text").onclick = () => mode(true);
$("prev").onclick = () => page(current - 1);
$("next").onclick = () => page(current + 1);
$("minus").onclick = () => setZoom(zoom - 20);
$("plus").onclick = () => setZoom(zoom + 20);
$("zoom").onclick = () => setZoom(100);
$("expand").onclick = () => {
  const full = $("source").classList.toggle("full");
  $("expand").setAttribute("aria-label", full ? "Close expanded view" : "Expand document");
  document.querySelector("aside").inert = full;
  document.querySelector(".actions").inert = full;
};
document.onkeydown = (e) => {
  if (e.key === "Escape") {
    menu(false);
    if ($("source").classList.contains("full")) $("expand").click();
  }
};
$("export").onclick = () => {
  const name = $("filename").textContent;
  const json = JSON.stringify({ schema_version: 1, filename: name, ...local, review: ai }, null, 2);
  const a = el("a");
  a.href = URL.createObjectURL(new Blob([json], { type: "application/json" }));
  a.download = name.replace(/\.pdf$/i, "") + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("review").onclick = () => {
  const n = Math.min(local.pages.length, 3);
  $("scope").textContent =
    "Send " +
    (n === 1 ? "page 1" : "pages 1–" + n) +
    " of " +
    $("filename").textContent +
    " as images, extracted text and local results supported by those pages.";
  $("agree").checked = false;
  $("send").disabled = true;
  $("consent").showModal();
};
$("agree").onchange = () => ($("send").disabled = !$("agree").checked);
$("cancel").onclick = () => $("consent").close();
$("send").onclick = async () => {
  if (!$("agree").checked) return;
  const id = revision,
    area = $("suggestions");
  $("consent").close();
  $("review").disabled = true;
  area.textContent = "Reviewing with Gemini…";
  try {
    const result = await post("/review", file, true);
    if (id !== revision) return;
    ai = result;
    area.textContent = ai.suggestions.length
      ? "Check the cited text before acting on any suggestion."
      : "No suggestions returned. Local checks still apply.";
    for (const s of ai.suggestions) {
      area.append(
        el("strong", s.title),
        el("blockquote", s.excerpt),
        citation(s),
        el("p", s.next_step),
      );
    }
  } catch (e) {
    if (id === revision)
      area.textContent = e.message + (ai ? " The previous review remains in the export." : "");
  } finally {
    if (id === revision) $("review").disabled = false;
  }
};
load(samples[0][1], samples[0][0]);
