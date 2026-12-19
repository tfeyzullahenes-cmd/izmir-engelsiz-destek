// Ortak arayüz yardımcıları
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function esc(v) {
  if (v === null || v === undefined) return "";
  return String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

const dfmt = new Intl.DateTimeFormat("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric" });

/** Material Symbols ikonu (ekran okuyuculardan gizli) */
export const icon = (name, cls = "") => `<span class="msi ${cls}" aria-hidden="true">${name}</span>`;
const dtfmt = new Intl.DateTimeFormat("tr-TR", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
const money = new Intl.NumberFormat("tr-TR", { style: "currency", currency: "TRY", maximumFractionDigits: 0 });
const num = new Intl.NumberFormat("tr-TR");

export const fmtDate = (v) => (v ? dfmt.format(new Date(v.length === 10 ? v + "T00:00:00" : v)) : "—");
export const fmtDateTime = (v) => (v ? dtfmt.format(new Date(v)) : "—");
export const fmtMoney = (v) => (v === null || v === undefined ? "—" : money.format(v));
export const fmtNum = (v) => (v === null || v === undefined ? "—" : num.format(v));
export const monthLabel = (ym) => {
  const [y, m] = ym.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString("tr-TR", { month: "short", year: "2-digit" });
};

// Durumlar renk + ikon + metin ile gösterilir (yalnızca renge dayanmaz)
const STATUS_STYLE = {
  alindi: ["b-info", "inbox"],
  inceleniyor: ["b-neutral", "hourglass_top"],
  eksik_belge: ["b-warn", "warning"],
  reddedildi: ["b-err", "cancel"],
  onaylandi: ["b-ok", "check_circle"],
  hazirlaniyor: ["b-neutral", "inventory_2"],
  kargoda: ["b-info", "local_shipping"],
  teslim_edildi: ["b-ok", "task_alt"],
  beklemede: ["b-warn", "schedule"],
  aktif: ["b-ok", "verified_user"],
  sona_erdi: ["b-neutral", "block"],
  gecerli: ["b-ok", "check_circle"],
  suresiz: ["b-ok", "all_inclusive"],
  yaklasiyor: ["b-warn", "schedule"],
  suresi_doldu: ["b-err", "error"],
  yok: ["b-err", "error"],
};
// Durumlar renk + ikon + metin ile gösterilir (yalnızca renge dayanmaz)
export function badge(code, label) {
  const [cls, ic] = STATUS_STYLE[code] || ["b-neutral", "circle"];
  return `<span class="badge ${cls}">${icon(ic)}<span class="visually-hidden">Durum: </span>${esc(label)}</span>`;
}

const ALERT_ICON = { warning: "warning", error: "error", info: "info", success: "check_circle" };

export function toast(message, type = "success") {
  const region = $("#toast-region");
  const el = document.createElement("div");
  el.className = `toast alert alert-${type}`;
  el.innerHTML = `${icon(ALERT_ICON[type] || "info")}<span>${esc(message)}</span>`;
  region.appendChild(el);
  setTimeout(() => el.remove(), type === "error" ? 8000 : 4500);
}

/** Uyarı kutusu. action: { href, label } verilirse sağda bağlantı gösterilir. */
export function alertBox(text, level = "info", title, action) {
  return `<div class="alert alert-${level}" role="${level === "error" ? "alert" : "note"}">
    <div class="alert-msg">${icon(ALERT_ICON[level] || "info")}<div>${title ? `<strong>${esc(title)}</strong>` : ""}${esc(text)}</div></div>
    ${action ? `<a href="${esc(action.href)}">${esc(action.label)}</a>` : ""}</div>`;
}

/** Modal pencere. render(body) içeriği; onSubmit(form) Promise döndürür, hata fırlatırsa mesaj gösterilir. */
export function openModal({ title, body, submitText = "Kaydet", onSubmit, wide = false, cancelText = "Vazgeç" }) {
  const dlg = $("#modal");
  const opener = document.activeElement;
  dlg.style.width = wide ? "min(900px, calc(100vw - 1.5rem))" : "";
  dlg.innerHTML = `
    <form method="dialog" novalidate>
      <div class="modal-head"><h2 id="modal-title">${esc(title)}</h2>
        <button type="button" class="close-x" data-close aria-label="Pencereyi kapat"><span class="msi" aria-hidden="true">close</span></button></div>
      <div class="modal-body">${body}<div class="form-error" aria-live="assertive"></div></div>
      <div class="modal-foot">
        <button type="button" class="btn" data-close>${esc(cancelText)}</button>
        ${onSubmit ? `<button type="submit" class="btn btn-primary">${esc(submitText)}</button>` : ""}
      </div>
    </form>`;
  const form = $("form", dlg);
  const close = () => { dlg.close(); if (opener && opener.focus) opener.focus(); };
  $$("[data-close]", dlg).forEach((b) => b.addEventListener("click", close));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!onSubmit) return close();
    const btn = $("button[type=submit]", form);
    const errBox = $(".form-error", form);
    errBox.innerHTML = "";
    if (!form.checkValidity()) {
      const bad = form.querySelector(":invalid");
      errBox.innerHTML = alertBox("Lütfen zorunlu alanları doldurun.", "error");
      bad && bad.focus();
      return;
    }
    btn.disabled = true;
    try {
      await onSubmit(form);
      close();
    } catch (err) {
      errBox.innerHTML = alertBox(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
  dlg.showModal();
  const first = dlg.querySelector("input, select, textarea, button[type=submit]");
  first && first.focus();
  return dlg;
}

export function formObject(form) {
  const out = {};
  new FormData(form).forEach((v, k) => {
    const el = form.elements[k];
    if (el && el.type === "checkbox") return;
    out[k] = typeof v === "string" ? v.trim() : v;
  });
  $$("input[type=checkbox]", form).forEach((c) => { if (c.name) out[c.name] = c.checked; });
  return out;
}

/** Boş metinleri null, sayıları number yapar */
export function clean(obj, numeric = []) {
  const o = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v === "") o[k] = null;
    else if (numeric.includes(k)) o[k] = Number(v);
    else o[k] = v;
  }
  return o;
}

export function field({ name, label, type = "text", value = "", required = false, hint, options, attrs = "", full = false }) {
  const id = `f-${name}-${Math.random().toString(36).slice(2, 7)}`;
  const hintId = hint ? `${id}-hint` : "";
  const common = `id="${id}" name="${name}" ${required ? "required aria-required=\"true\"" : ""} ${hint ? `aria-describedby="${hintId}"` : ""} ${attrs}`;
  let control;
  if (type === "select") {
    control = `<select ${common}>${options.map((o) => {
      const [val, lab] = Array.isArray(o) ? o : [o, o];
      return `<option value="${esc(val)}" ${String(val) === String(value ?? "") ? "selected" : ""}>${esc(lab)}</option>`;
    }).join("")}</select>`;
  } else if (type === "textarea") {
    control = `<textarea ${common}>${esc(value)}</textarea>`;
  } else if (type === "checkbox") {
    return `<div class="field ${full ? "full" : ""}"><label for="${id}"><input type="checkbox" ${common} ${value ? "checked" : ""}>${label}${required ? ' <span class="req" aria-hidden="true">*</span>' : ""}</label>${hint ? `<div class="hint" id="${hintId}">${hint}</div>` : ""}</div>`;
  } else {
    control = `<input type="${type}" ${common} value="${esc(value)}">`;
  }
  return `<div class="field ${full ? "full" : ""}"><label for="${id}">${esc(label)}${required ? ' <span class="req" aria-hidden="true">*</span>' : ""}</label>${control}${hint ? `<div class="hint" id="${hintId}">${esc(hint)}</div>` : ""}</div>`;
}

/** Erişilebilir tablo; mobilde kart görünümüne döner */
export function table({ columns, rows, empty = "Kayıt bulunamadı.", caption }) {
  if (!rows.length) return `<div class="card empty">${esc(empty)}</div>`;
  return `<div class="table-wrap"><table class="responsive">
    ${caption ? `<caption>${esc(caption)}</caption>` : ""}
    <thead><tr>${columns.map((c) => `<th scope="col" class="${c.num ? "num" : ""}">${esc(c.label)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${columns.map((c) => `<td data-label="${esc(c.label)}" class="${c.num ? "num" : ""}">${c.render ? c.render(r) : esc(r[c.key])}</td>`).join("")}</tr>`).join("")}</tbody>
  </table></div>`;
}

export function pagination(total, page, pageSize, onPage) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const id = "pg" + Math.random().toString(36).slice(2, 7);
  setTimeout(() => {
    const el = document.getElementById(id);
    if (!el) return;
    el.querySelector("[data-prev]")?.addEventListener("click", () => onPage(page - 1));
    el.querySelector("[data-next]")?.addEventListener("click", () => onPage(page + 1));
  });
  return `<nav class="pagination" id="${id}" aria-label="Sayfalama">
    <span class="muted">Toplam ${fmtNum(total)} kayıt • Sayfa ${page}/${pages}</span>
    <button class="btn btn-sm" data-prev ${page <= 1 ? "disabled" : ""}>‹ Önceki</button>
    <button class="btn btn-sm" data-next ${page >= pages ? "disabled" : ""}>Sonraki ›</button></nav>`;
}

/** Yatay çubuk grafik + veri tablosu (ekran okuyucu için) */
export function hbars(items, { label, value, format = fmtNum, title, max }) {
  if (!items.length) return `<p class="empty">Veri yok.</p>`;
  const top = max || Math.max(...items.map(value), 1);
  return `<div class="bars" role="img" aria-label="${esc(title || "Grafik")}: ${esc(items.map((i) => `${label(i)} ${format(value(i))}`).join(", "))}">
    ${items.map((i) => `<div class="bar-row" aria-hidden="true"><span>${esc(label(i))}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(0.5, (value(i) / top) * 100)}%"></div></div>
      <span class="bar-value">${esc(format(value(i)))}</span></div>`).join("")}
  </div>`;
}

/** Dikey sütun grafik (aylık) */
export function vbars(items, { label, value, format = fmtNum, title, limit }) {
  if (!items.length) return `<p class="empty">Veri yok.</p>`;
  const top = Math.max(...items.map(value), limit || 0, 1);
  return `<div role="img" aria-label="${esc(title || "Grafik")}: ${esc(items.map((i) => `${label(i)} ${format(value(i))}`).join(", "))}">
    <div class="vbars" aria-hidden="true">${items.map((i) => {
      const over = limit && value(i) > limit;
      return `<div class="vbar"><span class="v">${esc(format(value(i)))}</span><div class="col ${over ? "over" : ""}" style="height:${(value(i) / top) * 85}%"></div></div>`;
    }).join("")}</div>
    <div class="vlabels" aria-hidden="true">${items.map((i) => `<span>${esc(label(i))}</span>`).join("")}</div></div>`;
}

export function setTitle(t) {
  document.title = `${t} • İzmir Engelsiz Destek`;
}

export function loading(main) {
  main.innerHTML = `<p class="loading" role="status">Yükleniyor…</p>`;
}

// ---- İzmir'e özgü yardımcılar ---------------------------------------------------
export const IZMIR_DISTRICTS = [
  "Aliağa", "Balçova", "Bayındır", "Bayraklı", "Bergama", "Beydağ", "Bornova", "Buca", "Çeşme", "Çiğli", "Dikili",
  "Foça", "Gaziemir", "Güzelbahçe", "Karabağlar", "Karaburun", "Karşıyaka", "Kemalpaşa", "Kınık", "Kiraz", "Konak",
  "Menderes", "Menemen", "Narlıdere", "Ödemiş", "Seferihisar", "Selçuk", "Tire", "Torbalı", "Urla",
];

export const REPORT_REMARKS = {
  agir_surekli: "Ağır ve sürekli engelli",
  akulu_sandalye: "Akülü tekerlekli sandalye kullanır",
  bez_kullanir: "Bez kullanır (devlet hastanesi raporu)",
};

export const docLines = (text) => (text || "").split("\n").map((x) => x.trim()).filter(Boolean);

/** Bir hak/destek kartının ortak ayrıntıları (koşullar, belgeler, başvuru ve iletişim, kaynak). */
export function supportInfo(s, { open = false } = {}) {
  const conds = [];
  if (s.frequency_text) conds.push([s.once_only ? "event_available" : "autorenew", s.frequency_text]);
  if (s.min_disability_rate) conds.push(["percent", `%${s.min_disability_rate} ve üzeri engel oranı`]);
  if (s.requires_report) conds.push(["description", "Engelli sağlık kurulu raporu"]);
  if (s.required_remark_label) conds.push(["fact_check", `Raporda “${s.required_remark_label}” ibaresi`]);
  if (s.requires_no_health_insurance) conds.push(["health_and_safety", "Sağlık güvencesi bulunmamalı"]);
  const docs = docLines(s.required_documents);
  return `
    ${s.unit ? `<p class="unit">${icon("apartment")}<span>${esc(s.unit)}</span></p>` : ""}
    ${conds.length ? `<ul class="conds" aria-label="Koşullar">${conds.map(([ic, t]) => `<li>${icon(ic)}<span>${esc(t)}</span></li>`).join("")}</ul>` : ""}
    ${docs.length ? `<details class="more" ${open ? "open" : ""}><summary>Gerekli belgeler (${docs.length})</summary>
      <ol class="docs">${docs.map((d) => `<li>${esc(d)}</li>`).join("")}</ol></details>` : ""}
    ${s.application_info || s.contact_info ? `<details class="more" ${open ? "open" : ""}><summary>Başvuru ve iletişim</summary>
      ${s.application_info ? `<p>${esc(s.application_info)}</p>` : ""}
      ${s.contact_info ? `<p class="contact">${esc(s.contact_info)}</p>` : ""}</details>` : ""}
    ${s.source_url ? `<p class="src"><a href="${esc(s.source_url)}" target="_blank" rel="noopener">${icon("open_in_new")}<span>Kaynak: ${esc(sourceHost(s.source_url))}</span><span class="sr-only"> (yeni sekmede açılır)</span></a></p>` : ""}`;
}

const sourceHost = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return u; } };

// ---- Kurum ve tür gruplaması -------------------------------------------------
export const CATEGORY_ICONS = {
  maddi: "payments", ulasim: "directions_bus", medikal: "medical_services", bakim: "home_health",
  vergi: "receipt_long", indirim: "sell", sosyal: "theater_comedy", diger: "school", belge: "badge",
};
export const PROVIDER_NOTES = {
  devlet: "Bakanlıklar ve kamu kurumlarının sağladığı haklar. Başvurular ilgili kamu kurumuna (SYD Vakfı, Aile ve Sosyal Hizmetler İl Müdürlüğü, vergi dairesi, e-Devlet vb.) yapılır; bu sistem üzerinden başvuru alınmaz. Kaynak: aile.gov.tr",
  izmir: "İzmir Büyükşehir Belediyesi'nin sağladığı destekler. Medikal malzeme, bayram yardımı ve evde sağlık ve bakım hizmeti için bu sistemden başvurabilirsiniz. Kaynak: izmir.bel.tr",
};

let _taxonomy = null;
export async function taxonomy(api) {
  if (!_taxonomy) _taxonomy = await api("/api/public/taxonomy");
  return _taxonomy;
}

/** Destekleri önce kuruma (devlet / İzmir), sonra türe göre başlıklar altında gösterir. */
export function groupedSupports(list, tax, card) {
  const html = tax.providers.map((p) => {
    const inProv = list.filter((s) => s.provider === p.key);
    if (!inProv.length) return "";
    const cats = tax.categories.map((c) => {
      const items = inProv.filter((s) => s.category === c.key);
      if (!items.length) return "";
      const id = `g-${p.key}-${c.key}`;
      return `<section class="cat-group" aria-labelledby="${id}">
        <h3 class="cat-head" id="${id}">${icon(CATEGORY_ICONS[c.key] || "category")}<span>${esc(c.label)}</span><span class="count">${items.length}</span></h3>
        <div class="grid grid-2">${items.map(card).join("")}</div></section>`;
    }).join("");
    return `<section class="prov-section prov-${esc(p.key)}" aria-labelledby="p-${esc(p.key)}">
      <div class="prov-head"><h2 id="p-${esc(p.key)}">${icon(p.key === "devlet" ? "account_balance" : "location_city")}<span>${esc(p.label)}</span><span class="count">${inProv.length}</span></h2>
        <p>${esc(PROVIDER_NOTES[p.key] || "")}</p></div>${cats}</section>`;
  }).join("");
  return html || `<div class="card empty">Filtreye uygun destek bulunamadı.</div>`;
}

/** Kurum özet kutuları: tıklanınca o kuruma süzer. */
export function providerTiles(list, tax, active) {
  return `<div class="prov-tiles" role="group" aria-label="Kuruma göre süz">
    ${[{ key: "", label: "Tüm destekler" }, ...tax.providers].map((p) => {
      const n = p.key ? list.filter((s) => s.provider === p.key).length : list.length;
      return `<button type="button" class="prov-tile ${p.key ? "prov-" + esc(p.key) : ""}" data-prov="${esc(p.key)}" aria-pressed="${active === p.key}">
        <span class="num">${n}</span><span class="lbl">${esc(p.label)}</span></button>`;
    }).join("")}</div>`;
}
