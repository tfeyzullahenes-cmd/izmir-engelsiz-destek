// Personel (ve yönetici) ekranları
import { api, session, downloadDocument } from "./api.js";
import {
  $, $$, esc, badge, toast, alertBox, field, formObject, clean, openModal, table, pagination,
  fmtDate, fmtDateTime, fmtMoney, fmtNum, monthLabel, hbars, vbars, setTitle, icon,
  docLines, IZMIR_DISTRICTS, REPORT_REMARKS,
} from "./ui.js";

const insuranceLabel = (v) => (v === true ? "Var" : v === false ? "Yok" : "Belirtilmemiş");
function supportConditions(sp) {
  const c = [];
  if (sp.frequency_text) c.push(sp.frequency_text);
  if (sp.min_disability_rate) c.push(`%${sp.min_disability_rate} ve üzeri engel`);
  if (sp.requires_report) c.push("Engelli sağlık kurulu raporu");
  if (sp.required_remark_label) c.push(`Raporda “${sp.required_remark_label}” ibaresi`);
  if (sp.requires_no_health_insurance) c.push("Sağlık güvencesi bulunmamalı");
  return c.length ? c.map(esc).join("<br>") : "—";
}
const docsHtml = (t) => (docLines(t).length ? `<ol style="margin:0;padding-left:1.25rem">${docLines(t).map((d) => `<li>${esc(d)}</li>`).join("")}</ol>` : "—");

const isAdmin = () => session.user && session.user.role === "admin";
let optionsCache = null;
async function options() {
  if (!optionsCache) optionsCache = await api("/api/staff/options");
  return optionsCache;
}
function districtOptions(opts, province) {
  const out = [["", "Tümü"]];
  Object.entries(opts.provinces).forEach(([p, ds]) => {
    if (!province || province === p) ds.forEach((d) => out.push([d, province ? d : `${d} (${p})`]));
  });
  return out;
}

// ---- Başvuru listesi --------------------------------------------------------
const appFilter = { status: "", province: "", district: "", support_id: "", q: "", page: 1 };

export async function applicationsPage(main) {
  setTitle("Başvurular");
  const opts = await options();
  main.innerHTML = `
    <div class="page-head"><div><h1>Başvuru değerlendirme</h1><p>Vatandaş başvurularını inceleyin ve durumlarını güncelleyin.</p></div></div>
    <form class="filters card" id="af" role="search" aria-label="Başvuru filtreleri">
      ${field({ name: "q", label: "Ara (ad, T.C. veya başvuru no)", value: appFilter.q })}
      ${field({ name: "status", label: "Durum", type: "select", value: appFilter.status, options: [["", "Tümü"], ...Object.entries(opts.statuses)] })}
      ${field({ name: "province", label: "İl", type: "select", value: appFilter.province, options: [["", "Tümü"], ...Object.keys(opts.provinces)] })}
      ${field({ name: "district", label: "İlçe", type: "select", value: appFilter.district, options: districtOptions(opts, appFilter.province) })}
      ${field({ name: "support_id", label: "Hak / destek", type: "select", value: appFilter.support_id, options: [["", "Tümü"], ...opts.supports.map((s) => [s.id, s.name])] })}
      <div class="btn-row"><button class="btn btn-primary">Filtrele</button><button type="button" class="btn" id="af-reset">Temizle</button></div>
    </form>
    <div id="app-list" aria-live="polite"></div>`;
  const f = $("#af");
  f.province.addEventListener("change", () => {
    f.district.innerHTML = districtOptions(opts, f.province.value).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("");
  });
  f.addEventListener("submit", (e) => { e.preventDefault(); Object.assign(appFilter, formObject(f), { page: 1 }); load(); });
  $("#af-reset").addEventListener("click", () => { Object.assign(appFilter, { status: "", province: "", district: "", support_id: "", q: "", page: 1 }); applicationsPage(main); });
  async function load() {
    const box = $("#app-list");
    box.innerHTML = `<p class="loading">Yükleniyor…</p>`;
    const res = await api("/api/staff/applications", { query: { ...appFilter, page_size: 20 } });
    box.innerHTML = table({
      columns: [
        { label: "No", render: (a) => `<a href="#/p/basvuru/${a.id}">#${a.id}</a>` },
        { label: "Vatandaş", render: (a) => `${esc(a.citizen.full_name)}<br><small class="muted">${esc(a.citizen.tc_no)}</small>` },
        { label: "İlçe", render: (a) => esc(a.citizen.district || "—") },
        { label: "Hak / destek", render: (a) => esc(a.support_name) },
        { label: "Tarih", render: (a) => `<span class="nowrap">${fmtDate(a.created_at)}</span>` },
        { label: "Durum", render: (a) => badge(a.status, a.status_label) + (a.delivery ? `<br>${badge(a.delivery.status, a.delivery.status_label)}` : "") },
        { label: "", render: (a) => `<a class="btn btn-sm" href="#/p/basvuru/${a.id}">İncele</a>` },
      ],
      rows: res.items,
      empty: "Filtreye uygun başvuru yok.",
    }) + pagination(res.total, res.page, res.page_size, (p) => { appFilter.page = p; load(); });
  }
  await load();
}

// ---- Başvuru detayı ---------------------------------------------------------
export async function applicationDetailPage(main, id) {
  setTitle(`Başvuru #${id}`);
  const a = await api(`/api/staff/applications/${id}`);
  const meta = await api("/api/meta");
  const p = a.citizen_profile;
  const final = ["onaylandi", "reddedildi"].includes(a.status);
  main.innerHTML = `
    <p><a href="#/p/basvurular">← Başvuru listesine dön</a></p>
    <div class="page-head"><div><h1>#${a.id} • ${esc(a.support_name)}</h1>
      <p>${esc(p.full_name)} • ${fmtDateTime(a.created_at)}</p></div>
      <div>${badge(a.status, a.status_label)}</div></div>
    <div class="grid grid-2">
      <div>
        <section class="card" aria-labelledby="st-h">
          <h2 id="st-h">Durum güncelle</h2>
          ${a.allowed_next.length ? `<form id="st-form" novalidate>
            ${field({ name: "status", label: "Yeni durum", type: "select", required: true, options: [["", "Seçiniz"], ...a.allowed_next.map((s) => [s, meta.application_statuses[s]])] })}
            <div class="mt"></div>
            ${field({ name: "note", label: "Vatandaşa açıklama", type: "textarea", hint: "Eksik belge ve ret durumlarında zorunludur. Vatandaş bu metni görür." })}
            <div class="form-error" aria-live="assertive"></div>
            <button class="btn btn-primary mt">Durumu kaydet</button></form>`
          : `<p class="muted">Bu başvuru sonuçlandırılmıştır (${esc(a.status_label)}).</p>`}
          ${isAdmin() ? `<details class="mt"><summary><strong>Yönetici müdahalesi</strong></summary>
            <p class="muted">Durum geçiş kurallarının dışında değişiklik yapar. Denetim kaydına yazılır.</p>
            <form id="ov-form" novalidate>
              ${field({ name: "status", label: "Durum", type: "select", required: true, options: Object.entries(meta.application_statuses) })}
              <div class="mt"></div>${field({ name: "note", label: "Müdahale gerekçesi", type: "textarea", required: true })}
              <button class="btn btn-danger mt">Müdahaleyi uygula</button></form></details>` : ""}
        </section>
        ${a.is_device ? deviceBlock(a) : ""}
        <section class="card" aria-labelledby="h-h"><h2 id="h-h">İşlem geçmişi</h2>
          <ol class="timeline">${a.history.map((h) => `<li><div>${badge(h.status, h.status_label)}</div>
            <time>${fmtDateTime(h.changed_at)}</time> ${h.changed_by ? `<span class="muted">• ${esc(h.changed_by)}</span>` : ""}
            ${h.note ? `<div class="note">${esc(h.note)}</div>` : ""}</li>`).join("")}</ol></section>
      </div>
      <div>
        <section class="card"><h2>Vatandaş</h2><dl class="kv">
          <dt>Ad Soyad</dt><dd><a href="#/p/vatandas/${p.id}">${esc(p.full_name)}</a></dd>
          <dt>T.C.</dt><dd>${esc(p.tc_no)}</dd>
          <dt>Doğum tarihi</dt><dd>${fmtDate(p.birth_date)}</dd>
          <dt>İl / ilçe</dt><dd>${esc(p.province || "—")} / ${esc(p.district || "—")}</dd>
          <dt>Engel</dt><dd>${esc(p.disability_type || "—")} • %${esc(p.disability_rate ?? "—")}</dd>
          <dt>Rapor</dt><dd>${badge(p.report_state.code, p.report_state.label)}</dd>
          <dt>Hane geliri</dt><dd>${fmtMoney(p.household_income)}</dd>
          <dt>Sağlık güvencesi</dt><dd>${insuranceLabel(p.has_health_insurance)}</dd>
          <dt>Rapor ibareleri</dt><dd>${p.report && p.report.remark_labels.length ? p.report.remark_labels.map(esc).join("<br>") : "—"}</dd>
          <dt>Telefon</dt><dd>${esc(p.phone || "—")}</dd></dl></section>
        <section class="card"><h2>Başvuru bilgileri</h2><dl class="kv">
          <dt>Destek</dt><dd>${esc(a.support.name)}</dd>
          <dt>Kurum / tür</dt><dd>${esc(a.support.provider_label)} • ${esc(a.support.category_label)}</dd>
          ${a.support.unit ? `<dt>Birim</dt><dd>${esc(a.support.unit)}</dd>` : ""}
          <dt>Koşullar</dt><dd>${supportConditions(a.support)}</dd>
          <dt>Gerekli belgeler</dt><dd>${docsHtml(a.required_documents)}</dd>
          <dt>Vatandaş notu</dt><dd>${esc(a.citizen_note || "—")}</dd></dl></section>
        <section class="card"><h2>Belgeler</h2>
          ${a.documents.length ? `<ul>${a.documents.map((d) => `<li><button class="btn btn-sm" data-doc="${d.id}" data-name="${esc(d.original_name)}">${icon("download")}<span>${esc(d.doc_type)}</span></button> <span class="muted">${esc(d.original_name)} • ${fmtDateTime(d.uploaded_at)}</span></li>`).join("")}</ul>` : `<p class="muted">Belge yüklenmemiş.</p>`}
        </section>
      </div>
    </div>`;

  $$("[data-doc]", main).forEach((b) => b.addEventListener("click", () => downloadDocument(b.dataset.doc, b.dataset.name).catch((e) => toast(e.message, "error"))));
  const sf = $("#st-form");
  if (sf) sf.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error", sf);
    const body = formObject(sf);
    if (!body.status) { err.innerHTML = alertBox("Yeni durumu seçiniz.", "error"); sf.status.focus(); return; }
    if (["eksik_belge", "reddedildi"].includes(body.status) && !body.note) { err.innerHTML = alertBox("Bu durum için vatandaşa açıklama yazmalısınız.", "error"); sf.note.focus(); return; }
    try {
      await api(`/api/staff/applications/${id}/status`, { method: "POST", body });
      toast("Başvuru durumu güncellendi.");
      applicationDetailPage(main, id);
    } catch (ex) { err.innerHTML = alertBox(ex.message, "error"); }
  });
  const of = $("#ov-form");
  if (of) of.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(`/api/admin/applications/${id}/override`, { method: "POST", body: formObject(of) });
      toast("Yönetici müdahalesi uygulandı.", "warning");
      applicationDetailPage(main, id);
    } catch (ex) { toast(ex.message, "error"); }
  });
  const sd = $("#start-delivery");
  if (sd) sd.addEventListener("click", async () => {
    try {
      await api(`/api/staff/applications/${id}/delivery`, { method: "POST", body: {} });
      toast("Stoktan düşüldü, teslimat süreci başlatıldı.");
      applicationDetailPage(main, id);
    } catch (ex) { toast(ex.message, "error"); }
  });
  const ud = $("#upd-delivery");
  if (ud) ud.addEventListener("click", () => deliveryModal(a.delivery, () => applicationDetailPage(main, id)));
  void final;
}

function deviceBlock(a) {
  if (a.delivery) {
    const d = a.delivery;
    return `<section class="card"><h2>Malzeme teslimatı</h2><dl class="kv">
      <dt>Malzeme</dt><dd>${esc(d.device_name)}</dd><dt>Durum</dt><dd>${badge(d.status, d.status_label)}</dd>
      <dt>Kargo</dt><dd>${esc(d.cargo_company || "—")}</dd><dt>Takip no</dt><dd>${esc(d.tracking_no || "—")}</dd>
      <dt>Teslim</dt><dd>${fmtDateTime(d.delivered_at)}</dd></dl>
      ${d.status !== "teslim_edildi" ? `<button class="btn btn-primary mt" id="upd-delivery">Teslimatı güncelle</button>` : ""}</section>`;
  }
  return `<section class="card"><h2>Malzeme teslimatı</h2>
    <p>Stok durumu: <strong>${fmtNum(a.stock ?? 0)} adet</strong> (${esc(a.support.device_name)})</p>
    ${a.status === "onaylandi"
      ? (a.stock > 0 ? `<button class="btn btn-primary" id="start-delivery">Stoktan düş ve teslimatı başlat</button>` : alertBox("Stokta ürün yok. Temin edildikten sonra teslimat başlatılabilir.", "warning"))
      : `<p class="muted">Teslimat süreci başvuru onaylandıktan sonra başlatılabilir.</p>`}</section>`;
}

function deliveryModal(d, after) {
  openModal({
    title: `Teslimat güncelle – ${d.device_name}`,
    body: `<div class="form-grid">
      ${field({ name: "status", label: "Teslimat durumu", type: "select", value: d.status, required: true, options: [["hazirlaniyor", "Temin / hazırlık"], ["kargoda", "Kargoya verildi"], ["teslim_edildi", "Teslim edildi"]] })}
      ${field({ name: "cargo_company", label: "Kargo firması", value: d.cargo_company || "" })}
      ${field({ name: "tracking_no", label: "Kargo takip numarası", value: d.tracking_no || "", full: true, hint: "Vatandaş bu numarayı kendi panelinde görür." })}</div>`,
    onSubmit: async (form) => {
      await api(`/api/staff/deliveries/${d.id}`, { method: "PUT", body: formObject(form) });
      toast("Teslimat bilgisi güncellendi.");
      after();
    },
  });
}

// ---- Vatandaşlar ------------------------------------------------------------
export async function citizensPage(main) {
  setTitle("Vatandaşlar");
  const opts = await options();
  main.innerHTML = `
    <div class="page-head"><div><h1>Vatandaş kayıtları</h1><p>Ad-soyad veya tam T.C. kimlik numarası ile arayın. Kayıt görüntülemeleri denetim kaydına yazılır.</p></div></div>
    <form class="filters card" id="cf" role="search" aria-label="Vatandaş arama">
      ${field({ name: "q", label: "Ad soyad veya T.C." })}
      ${field({ name: "district", label: "İlçe", type: "select", options: districtOptions(opts) })}
      <button class="btn btn-primary">Ara</button></form>
    <div id="c-list" aria-live="polite"></div>`;
  const f = $("#cf");
  const load = async () => {
    const rows = await api("/api/staff/citizens", { query: formObject(f) });
    $("#c-list").innerHTML = table({
      columns: [
        { label: "Ad Soyad", render: (c) => `<a href="#/p/vatandas/${c.id}">${esc(c.full_name)}</a>` },
        { label: "T.C.", key: "tc_no" },
        { label: "İlçe", render: (c) => esc(`${c.district || "—"} / ${c.province || "—"}`) },
        { label: "Engel", render: (c) => `${esc(c.disability_type || "—")} • %${esc(c.disability_rate ?? "—")}` },
        { label: "Rapor", render: (c) => badge(c.report_state.code, c.report_state.label) },
      ],
      rows,
    });
  };
  f.addEventListener("submit", (e) => { e.preventDefault(); load(); });
  await load();
}

export async function citizenDetailPage(main, id) {
  setTitle("Vatandaş kaydı");
  const d = await api(`/api/staff/citizens/${id}`);
  const p = d.profile;
  main.innerHTML = `
    <p><a href="#/p/vatandaslar">← Vatandaş listesine dön</a></p>
    <div class="page-head"><div><h1>${esc(p.full_name)}</h1><p>T.C. ${esc(p.tc_no)}</p></div>
      <div class="btn-row"><button class="btn" id="edit">Profili düzenle</button><button class="btn" id="add-rep">Rapor ekle</button>
      <button class="btn" id="add-chk">Kontrol ekle</button><button class="btn btn-primary" id="add-g">Vasi tanımla</button></div></div>
    <div class="grid grid-2">
      <section class="card"><h2>Profil</h2><dl class="kv">
        <dt>Doğum tarihi</dt><dd>${fmtDate(p.birth_date)}</dd><dt>Telefon</dt><dd>${esc(p.phone || "—")}</dd>
        <dt>İl / ilçe</dt><dd>${esc(p.province || "—")} / ${esc(p.district || "—")}</dd>
        <dt>Engel durumu</dt><dd>${esc(p.disability_type || "—")}</dd><dt>Engel oranı</dt><dd>%${esc(p.disability_rate ?? "—")}</dd>
        <dt>Hane geliri</dt><dd>${fmtMoney(p.household_income)}</dd><dt>Sağlık güvencesi</dt><dd>${insuranceLabel(p.has_health_insurance)}</dd>
        <dt>Rapor</dt><dd>${badge(p.report_state.code, p.report_state.label)}</dd></dl></section>
      <section class="card"><h2>Vasi / yetkili yakınlar</h2>
        ${d.guardians.length ? `<ul>${d.guardians.map((g) => `<li>${esc(g.guardian.full_name)} (${esc(g.relation_type)}) ${badge(g.status, g.status_label)}</li>`).join("")}</ul>` : `<p class="muted">Tanımlı yok.</p>`}</section>
    </div>
    <h2>Sağlık kurulu raporları</h2>
    ${table({ columns: [
      { label: "Rapor no", render: (r) => esc(r.report_no || "—") }, { label: "Hastane", render: (r) => esc(r.hospital || "—") },
      { label: "Oran", render: (r) => (r.disability_rate != null ? "%" + r.disability_rate : "—") },
      { label: "Başlangıç", render: (r) => fmtDate(r.start_date) }, { label: "Bitiş", render: (r) => (r.end_date ? fmtDate(r.end_date) : "Süresiz") },
      { label: "İbareler", render: (r) => (r.remark_labels.length ? r.remark_labels.map(esc).join("<br>") : "—") },
      { label: "Durum", render: (r) => badge(r.state.code, r.state.label) }], rows: d.reports })}
    <h2 class="mt">Klinik kontroller</h2>
    ${table({ columns: [{ label: "Tarih", render: (c) => fmtDate(c.check_date) }, { label: "Klinik", key: "clinic" }, { label: "Not", render: (c) => esc(c.notes || "—") }], rows: d.clinic_checks })}
    <h2 class="mt">Başvurular</h2>
    ${table({ columns: [
      { label: "No", render: (a) => `<a href="#/p/basvuru/${a.id}">#${a.id}</a>` }, { label: "Destek", key: "support_name" },
      { label: "Tarih", render: (a) => fmtDate(a.created_at) }, { label: "Durum", render: (a) => badge(a.status, a.status_label) }], rows: d.applications })}`;

  const reload = () => citizenDetailPage(main, id);
  $("#edit").addEventListener("click", () => openModal({
    title: "Vatandaş profilini düzenle", wide: true,
    body: `<div class="form-grid">
      ${field({ name: "first_name", label: "Ad", value: p.first_name })}${field({ name: "last_name", label: "Soyad", value: p.last_name })}
      ${field({ name: "phone", label: "Telefon", value: p.phone })}${field({ name: "birth_date", label: "Doğum tarihi", type: "date", value: p.birth_date })}
      ${field({ name: "disability_type", label: "Engel durumu", value: p.disability_type })}${field({ name: "disability_rate", label: "Engel oranı", type: "number", value: p.disability_rate, attrs: 'min="0" max="100"' })}
      ${field({ name: "province", label: "İl", value: p.province })}${field({ name: "district", label: "İlçe", type: "select", value: p.district, options: [["", "Seçiniz"], ...IZMIR_DISTRICTS] })}
      ${field({ name: "household_income", label: "Hane geliri", type: "number", value: p.household_income, attrs: 'min="0"' })}
      ${field({ name: "has_health_insurance", label: "Sağlık güvencesi", type: "select", value: p.has_health_insurance == null ? "" : String(p.has_health_insurance), options: [["", "Belirtilmemiş"], ["true", "Var"], ["false", "Yok"]] })}</div>`,
    onSubmit: async (form) => {
      const body = clean(formObject(form), ["disability_rate", "household_income"]);
      if (body.has_health_insurance === "" || body.has_health_insurance == null) delete body.has_health_insurance;
      else body.has_health_insurance = body.has_health_insurance === "true";
      await api(`/api/staff/citizens/${id}`, { method: "PUT", body });
      toast("Profil güncellendi."); reload();
    },
  }));
  $("#add-rep").addEventListener("click", () => openModal({
    title: "Sağlık kurulu raporu ekle",
    body: `<div class="form-grid">
      ${field({ name: "report_no", label: "Rapor no" })}${field({ name: "hospital", label: "Hastane" })}
      ${field({ name: "disability_rate", label: "Engel oranı", type: "number", attrs: 'min="0" max="100"' })}<div></div>
      ${field({ name: "start_date", label: "Başlangıç", type: "date", required: true })}${field({ name: "end_date", label: "Bitiş (süresizse boş)", type: "date" })}
      <fieldset class="field full"><legend class="label">Rapordaki ibareler</legend>
        ${Object.entries(REPORT_REMARKS).map(([k, v]) => `<label style="display:flex;gap:.5rem;align-items:center;min-height:36px"><input type="checkbox" name="remark" value="${k}">${esc(v)}</label>`).join("")}</fieldset>
      ${field({ name: "description", label: "Açıklama", type: "textarea", full: true })}</div>`,
    onSubmit: async (form) => {
      const body = clean(formObject(form), ["disability_rate"]);
      delete body.remark;
      body.remarks = [...form.querySelectorAll('input[name="remark"]:checked')].map((x) => x.value);
      await api(`/api/staff/citizens/${id}/reports`, { method: "POST", body });
      toast("Rapor eklendi."); reload();
    },
  }));
  $("#add-chk").addEventListener("click", () => openModal({
    title: "Klinik kontrol ekle",
    body: `<div class="form-grid">${field({ name: "check_date", label: "Tarih", type: "date", required: true })}${field({ name: "clinic", label: "Klinik", required: true })}
      ${field({ name: "notes", label: "Not", type: "textarea", full: true })}</div>`,
    onSubmit: async (form) => {
      await api(`/api/staff/citizens/${id}/clinic-checks`, { method: "POST", body: clean(formObject(form)) });
      toast("Kontrol kaydı eklendi."); reload();
    },
  }));
  $("#add-g").addEventListener("click", () => guardianCreateModal(Number(id), reload));
}

function guardianCreateModal(citizenId, after) {
  openModal({
    title: "Vasi / yetkili yakın tanımla", wide: true,
    body: `${alertBox("Vasilik kararı veya yakınlık belgesinin aslını inceledikten sonra kaydedin. Kayıt doğrulanmış (aktif) olarak oluşturulur.", "info")}
      <div class="form-grid">
      ${field({ name: "tc_no", label: "Vasinin T.C. kimlik no", required: true, attrs: 'inputmode="numeric" maxlength="11"' })}
      ${field({ name: "relation_type", label: "Yakınlık / temsil ilişkisi", required: true })}
      ${field({ name: "first_name", label: "Ad", required: true })}${field({ name: "last_name", label: "Soyad", required: true })}
      ${field({ name: "phone", label: "Telefon" })}${field({ name: "legal_document_ref", label: "Vesayet kararı / belge no" })}
      ${field({ name: "password", label: "Geçici şifre", type: "password", hint: "Vasinin hesabı yoksa zorunludur.", full: true, attrs: 'autocomplete="new-password"' })}</div>`,
    onSubmit: async (form) => {
      await api("/api/staff/guardians", { method: "POST", body: { ...clean(formObject(form)), citizen_user_id: citizenId } });
      toast("Vasi yetkilendirmesi kaydedildi."); after();
    },
  });
}

// ---- Vasi doğrulama ---------------------------------------------------------
export async function guardiansPage(main, status = "beklemede") {
  setTitle("Vasi doğrulama");
  const rows = await api("/api/staff/guardians", { query: { status } });
  main.innerHTML = `
    <div class="page-head"><div><h1>Vasi / yetkili yakın doğrulama</h1><p>Vatandaşların oluşturduğu yetkilendirme talepleri ve mevcut yetkiler</p></div></div>
    <form class="filters" id="gf">${field({ name: "status", label: "Durum", type: "select", value: status, options: [["", "Tümü"], ["beklemede", "Doğrulama bekliyor"], ["aktif", "Yetkili"], ["sona_erdi", "Sona erdi"], ["reddedildi", "Reddedildi"]] })}</form>
    ${table({ columns: [
      { label: "Vasi", render: (r) => `${esc(r.guardian.full_name)}<br><small class="muted">${esc(r.guardian.tc_no)}</small>` },
      { label: "Vatandaş", render: (r) => `<a href="#/p/vatandas/${r.citizen.id}">${esc(r.citizen.full_name)}</a>` },
      { label: "Yakınlık", key: "relation_type" },
      { label: "Belge", render: (r) => esc(r.legal_document_ref || "—") },
      { label: "Durum", render: (r) => badge(r.status, r.status_label) },
      { label: "Tarih", render: (r) => fmtDate(r.created_at) },
      { label: "İşlem", render: (r) => r.status === "beklemede"
        ? `<div class="btn-row"><button class="btn btn-sm btn-primary" data-act="approve" data-id="${r.id}">Doğrula</button><button class="btn btn-sm btn-danger" data-act="reject" data-id="${r.id}">Reddet</button></div>`
        : r.status === "aktif" ? `<button class="btn btn-sm btn-danger" data-act="revoke" data-id="${r.id}">Sona erdir</button>` : "—" },
    ], rows, empty: "Kayıt yok." })}`;
  $("#gf").addEventListener("change", (e) => guardiansPage(main, e.target.value));
  const labels = { approve: "Yetkiyi doğrula", reject: "Talebi reddet", revoke: "Yetkiyi sona erdir" };
  $$("[data-act]", main).forEach((b) => b.addEventListener("click", () => openModal({
    title: labels[b.dataset.act], submitText: labels[b.dataset.act],
    body: `${b.dataset.act === "approve" ? alertBox("Vasilik/yakınlık belgelerinin aslını incelediğinizi onaylıyorsunuz.", "warning") : ""}
      ${field({ name: "note", label: "Not", type: "textarea", required: b.dataset.act !== "approve" })}`,
    onSubmit: async (form) => {
      await api(`/api/staff/guardians/${b.dataset.id}/decision`, { method: "POST", body: { action: b.dataset.act, note: form.note.value.trim() || null } });
      toast("İşlem kaydedildi."); guardiansPage(main, status);
    },
  })));
}

// ---- Cihaz ve stok ----------------------------------------------------------
export async function devicesPage(main) {
  setTitle("Medikal malzeme ve stok");
  const rows = await api("/api/staff/devices");
  main.innerHTML = `
    <div class="page-head"><div><h1>Medikal malzeme ve stok</h1><p>Engelli Çalışmaları Şube Müdürlüğü depo stok miktarları (demo verisi)</p></div>
      ${isAdmin() ? `<button class="btn btn-primary" id="add-dev">Malzeme ekle</button>` : ""}</div>
    ${table({ columns: [
      { label: "Malzeme", render: (d) => `<strong>${esc(d.name)}</strong>${d.is_active ? "" : ' <span class="badge b-neutral">Pasif</span>'}` },
      { label: "Tür", key: "device_type" },
      { label: "Stok", num: true, render: (d) => (d.quantity < 3 ? badge(d.quantity === 0 ? "reddedildi" : "eksik_belge", `${d.quantity} adet`) : `${d.quantity} adet`) },
      { label: "Bekleyen teslimat", num: true, render: (d) => fmtNum(d.pending_deliveries) },
      { label: "İşlem", render: (d) => `<div class="btn-row"><button class="btn btn-sm" data-stock="${d.id}">Stok güncelle</button>${isAdmin() ? `<button class="btn btn-sm" data-edit="${d.id}">Düzenle</button>` : ""}</div>` },
    ], rows })}`;
  $$("[data-stock]", main).forEach((b) => b.addEventListener("click", () => {
    const d = rows.find((x) => x.id === Number(b.dataset.stock));
    openModal({
      title: `Stok güncelle – ${d.name}`,
      body: `<p>Mevcut stok: <strong>${d.quantity}</strong></p><div class="form-grid">
        ${field({ name: "change", label: "Değişim (giriş +, çıkış −)", type: "number", required: true, attrs: 'step="1"' })}
        ${field({ name: "reason", label: "Neden", required: true, hint: "Örn. Satın alma, sayım farkı" })}</div>`,
      onSubmit: async (form) => {
        await api(`/api/staff/devices/${d.id}/stock`, { method: "POST", body: { change: Number(form.change.value), reason: form.reason.value.trim() } });
        toast("Stok güncellendi."); devicesPage(main);
      },
    });
  }));
  const devForm = (d = {}) => `<div class="form-grid">
    ${field({ name: "name", label: "Malzeme adı", value: d.name, required: true })}${field({ name: "device_type", label: "Tür", value: d.device_type || "Medikal malzeme", required: true })}
    ${field({ name: "is_active", label: "Aktif", type: "checkbox", value: d.is_active ?? true })}
    ${field({ name: "description", label: "Açıklama", type: "textarea", value: d.description, full: true })}</div>`;
  $("#add-dev")?.addEventListener("click", () => openModal({
    title: "Malzeme ekle", body: devForm(),
    onSubmit: async (form) => { await api("/api/admin/devices", { method: "POST", body: clean(formObject(form)) }); toast("Malzeme eklendi."); devicesPage(main); },
  }));
  $$("[data-edit]", main).forEach((b) => b.addEventListener("click", () => {
    const d = rows.find((x) => x.id === Number(b.dataset.edit));
    openModal({
      title: "Malzemeyi düzenle", body: devForm(d),
      onSubmit: async (form) => { await api(`/api/admin/devices/${d.id}`, { method: "PUT", body: clean(formObject(form)) }); toast("Malzeme güncellendi."); devicesPage(main); },
    });
  }));
}

// ---- Teslimatlar ------------------------------------------------------------
export async function deliveriesPage(main, status = "") {
  setTitle("Teslimatlar");
  const rows = await api("/api/staff/deliveries", { query: { status } });
  main.innerHTML = `
    <div class="page-head"><div><h1>Malzeme teslimatları</h1><p>Temin, kargo ve teslim süreçleri</p></div></div>
    <form class="filters" id="df">${field({ name: "status", label: "Durum", type: "select", value: status, options: [["", "Tümü"], ["hazirlaniyor", "Temin / hazırlık"], ["kargoda", "Kargoya verildi"], ["teslim_edildi", "Teslim edildi"]] })}</form>
    ${table({ columns: [
      { label: "Başvuru", render: (d) => `<a href="#/p/basvuru/${d.application_id}">#${d.application_id}</a>` },
      { label: "Vatandaş", render: (d) => `${esc(d.citizen_name)}<br><small class="muted">${esc(d.district || "")}</small>` },
      { label: "Malzeme", key: "device_name" },
      { label: "Durum", render: (d) => badge(d.status, d.status_label) },
      { label: "Kargo / takip", render: (d) => (d.tracking_no ? `${esc(d.cargo_company)}<br><small>${esc(d.tracking_no)}</small>` : "—") },
      { label: "Oluşturma", render: (d) => fmtDate(d.created_at) },
      { label: "", render: (d) => (d.status !== "teslim_edildi" ? `<button class="btn btn-sm" data-upd="${d.id}">Güncelle</button>` : `<small class="muted">${fmtDate(d.delivered_at)}</small>`) },
    ], rows, empty: "Teslimat kaydı yok." })}`;
  $("#df").addEventListener("change", (e) => deliveriesPage(main, e.target.value));
  $$("[data-upd]", main).forEach((b) => b.addEventListener("click", () => deliveryModal(rows.find((x) => x.id === Number(b.dataset.upd)), () => deliveriesPage(main, status))));
}

// ---- Raporlar ---------------------------------------------------------------
const repFilter = { start: "", end: "", province: "", district: "", support_id: "", category: "" };

export async function reportsPage(main) {
  setTitle("Raporlar");
  const opts = await options();
  main.innerHTML = `
    <div class="page-head"><div><h1>Raporlama ve istatistikler</h1><p>Başvuru dağılımı, teslim edilen malzemeler ve sonuçlandırma süreleri</p></div>
      <button class="btn" onclick="window.print()">Yazdır</button></div>
    <form class="filters card" id="rf" aria-label="Rapor filtreleri">
      ${field({ name: "start", label: "Başlangıç", type: "date", value: repFilter.start })}
      ${field({ name: "end", label: "Bitiş", type: "date", value: repFilter.end })}
      ${field({ name: "province", label: "İl", type: "select", value: repFilter.province, options: [["", "Tümü"], ...Object.keys(opts.provinces)] })}
      ${field({ name: "district", label: "İlçe", type: "select", value: repFilter.district, options: districtOptions(opts, repFilter.province) })}
      ${field({ name: "category", label: "Destek türü", type: "select", value: repFilter.category, options: [["", "Tümü"], ...Object.entries(opts.support_categories)] })}
      ${field({ name: "support_id", label: "Hak / destek", type: "select", value: repFilter.support_id, options: [["", "Tümü"], ...opts.supports.map((s) => [s.id, s.name])] })}
      <div class="btn-row"><button class="btn btn-primary">Uygula</button><button type="button" class="btn" id="rf-reset">Temizle</button></div>
    </form>
    <div id="rep"></div>`;
  const f = $("#rf");
  f.province.addEventListener("change", () => {
    f.district.innerHTML = districtOptions(opts, f.province.value).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("");
  });
  f.addEventListener("submit", (e) => { e.preventDefault(); Object.assign(repFilter, formObject(f)); load(); });
  $("#rf-reset").addEventListener("click", () => { Object.keys(repFilter).forEach((k) => (repFilter[k] = "")); reportsPage(main); });

  async function load() {
    const box = $("#rep");
    box.innerHTML = `<p class="loading">Hesaplanıyor…</p>`;
    const r = await api("/api/reports/summary", { query: repFilter });
    const t = r.totals;
    box.innerHTML = `
      <div class="grid grid-4">
        <div class="card stat"><div class="num">${fmtNum(t.applications)}</div><div class="lbl">Toplam başvuru</div></div>
        <div class="card stat"><div class="num">${fmtNum(t.approved)}</div><div class="lbl">Onaylanan</div></div>
        <div class="card stat"><div class="num">${fmtNum(t.pending)}</div><div class="lbl">Sonuçlanmamış</div></div>
        <div class="card stat"><div class="num">${t.avg_resolution_days ?? "—"} <small>gün</small></div><div class="lbl">Ort. sonuçlandırma süresi</div></div>
      </div>
      <div class="grid grid-2">
        <section class="card"><h2>Aylık başvuru sayısı</h2>
          ${vbars(r.monthly, { label: (m) => monthLabel(m.month), value: (m) => m.applications, title: "Aylık başvuru sayısı" })}
          <details class="data-table"><summary>Tablo olarak göster</summary>${table({ columns: [
            { label: "Ay", render: (m) => monthLabel(m.month) }, { label: "Başvuru", num: true, render: (m) => fmtNum(m.applications) }], rows: r.monthly })}</details>
        </section>
        <section class="card"><h2>Başvuru durumları</h2>
          ${hbars(r.status_counts, { label: (s) => s.label, value: (s) => s.count, title: "Başvuru durumları" })}</section>
      </div>
      <section class="card"><h2>İlçe bazlı başvuru dağılımı</h2>
        ${hbars(r.by_district.slice(0, 12), { label: (d) => d.district, value: (d) => d.applications, title: "İlçe bazlı başvuru sayıları" })}
        <details class="data-table"><summary>Tablo olarak göster</summary>${table({ columns: [
          { label: "İlçe", key: "district" }, { label: "Başvuru", num: true, render: (d) => fmtNum(d.applications) },
          { label: "Onay", num: true, render: (d) => fmtNum(d.approved) }, { label: "Ret", num: true, render: (d) => fmtNum(d.rejected) }], rows: r.by_district })}</details>
      </section>
      <div class="grid grid-2">
        <section class="card"><h2>Desteğe göre başvurular</h2>
          ${hbars(r.by_support, { label: (s) => s.support, value: (s) => s.applications, title: "Desteğe göre başvuru sayıları" })}</section>
        <section class="card"><h2>Teslim edilen medikal malzemeler</h2>
          ${hbars(r.by_device, { label: (s) => s.device, value: (s) => s.delivered, title: "Teslim edilen malzeme sayıları" })}</section>
      </div>
      <section class="card"><h2>Desteğe göre ortalama sonuçlandırma süresi</h2>
        ${hbars(r.resolution_by_support, { label: (s) => s.support, value: (s) => s.avg_days, format: (v) => `${v} gün`, title: "Ortalama sonuçlandırma süresi" })}</section>`;
  }
  await load();
}
