// Vatandaş ve vasi ekranları
import { api, citizenApi, session, downloadDocument } from "./api.js";
import {
  $, $$, esc, badge, toast, alertBox, field, formObject, clean, openModal, table,
  fmtDate, fmtDateTime, fmtMoney, setTitle, icon, supportInfo, docLines, IZMIR_DISTRICTS,
  taxonomy, groupedSupports, providerTiles,
} from "./ui.js";

const insuranceLabel = (v) => (v === true ? "Var" : v === false ? "Yok" : "Belirtilmemiş");

const isGuardian = () => session.user && session.user.role === "guardian";

function wardBanner() {
  if (!isGuardian() || !session.ward) return "";
  return `<div class="ward-banner" role="note"><span>${icon("supervisor_account")} <strong>${esc(session.ward.full_name)}</strong> adına vasi/yetkili yakın olarak işlem yapıyorsunuz.</span>
    <a class="btn btn-sm" href="#/vasi">Kişi değiştir</a></div>`;
}

function reportStateBlock(st) {
  return badge(st.code, st.label);
}

// ---- Vasi: yetkili olunan kişiler -------------------------------------------
export async function wardsPage(main) {
  setTitle("Yetkili olduğum kişiler");
  const me = await api("/api/auth/me");
  session.setUser({ ...session.user, ...me });
  const wards = me.wards || [];
  main.innerHTML = `
    <div class="page-head"><div><h1>Yetkili olduğum kişiler</h1>
      <p>Kendi hesabınızla giriş yaptınız. Yalnızca kurum tarafından doğrulanmış yetkileriniz kapsamındaki kişilerin bilgilerine erişebilirsiniz.</p></div></div>
    <div class="grid grid-2">
      ${wards.map((w) => `<div class="card">
        <h2>${esc(w.full_name)}</h2>
        <p>Yakınlık: <strong>${esc(w.relation_type)}</strong></p>
        <p>${badge(w.status, w.status_label)}</p>
        ${w.status === "aktif"
          ? `<button class="btn btn-primary" data-ward='${esc(JSON.stringify({ citizen_id: w.citizen_id, full_name: w.full_name }))}'>Bu kişi adına devam et</button>`
          : `<p class="muted">${w.status === "beklemede" ? "Yetkiniz kurum tarafından doğrulandıktan sonra erişebilirsiniz." : "Bu yetki aktif değil."}</p>`}
      </div>`).join("") || `<div class="card empty">Size tanımlanmış bir yetkilendirme bulunmuyor. Vasilik/yakınlık belgelerinizle kuruma başvurunuz.</div>`}
    </div>`;
  $$("[data-ward]", main).forEach((b) => b.addEventListener("click", () => {
    session.ward = JSON.parse(b.dataset.ward);
    toast(`${session.ward.full_name} adına işlem yapıyorsunuz.`, "info");
    location.hash = "#/panel";
  }));
}

// ---- Ana sayfa --------------------------------------------------------------
export async function dashboardPage(main) {
  setTitle("Ana sayfa");
  const d = await citizenApi("/dashboard");
  const p = d.profile;
  const STATE_SHORT = { gecerli: "Geçerli", suresiz: "Süresiz", yaklasiyor: "Yenileme yaklaşıyor", suresi_doldu: "Süresi doldu", yok: "Rapor yok" };
  main.innerHTML = `
    ${wardBanner()}
    <div class="page-head"><div><h1>Merhaba, ${esc(p.first_name)}</h1><p>Başvurularınızın ve raporunuzun güncel durumu</p></div>
      <a class="btn btn-primary" href="#/destekler">${icon("add_circle")}<span>Yeni başvuru yap</span></a></div>
    ${d.alerts.length ? `<section class="alerts" aria-label="Önemli bildirimler">${d.alerts.map((a) => alertBox(a.text, a.level, null, a.action)).join("")}</section>` : ""}
    <section class="grid grid-4" aria-label="Başvuru durumu özeti">
      ${[["alindi", "Alındı"], ["inceleniyor", "Sosyal değerlendirmede"], ["eksik_belge", "Eksik belge"], ["onaylandi", "Onaylandı"]].map(([k, l]) =>
        `<article class="card stat"><div>${badge(k, l)}</div><p class="num" style="margin:0">${d.counts[k]}</p></article>`).join("")}
    </section>
    <div class="grid grid-2">
      <article class="card" aria-labelledby="rep-h">
        <div class="page-head" style="margin-bottom:var(--g-md)"><h2 id="rep-h" style="margin:0">Sağlık kurulu raporu</h2>
          ${badge(p.report_state.code, STATE_SHORT[p.report_state.code] || p.report_state.label)}</div>
        ${p.report ? `<dl class="tiles">
          <div class="tile"><dt>Engel oranı</dt><dd class="big">%${esc(p.disability_rate)}</dd></div>
          <div class="tile"><dt>Durum</dt><dd class="strong">${esc(p.report_state.label)}</dd></div>
          <div class="tile span-2"><dt>Hastane</dt><dd class="strong">${esc(p.report.hospital || "—")}</dd></div>
          <div class="tile"><dt>Başlangıç</dt><dd>${fmtDate(p.report.start_date)}</dd></div>
          <div class="tile"><dt>Bitiş</dt><dd>${p.report.end_date ? fmtDate(p.report.end_date) : "Süresiz"}</dd></div>
        </dl>` : alertBox("Rapor kaydı bulunamadı.", "warning")}
        <div class="card-foot" style="margin-top:auto;padding-top:var(--g-md)"><a class="link-more" href="#/raporlar">Rapor ve kontrol geçmişi →</a></div>
      </article>
      <article class="card" aria-labelledby="last-h">
        <h2 id="last-h">Son başvurular</h2>
        ${d.recent_applications.length ? `<ul class="list-tiles">${d.recent_applications.map((a) => `
          <li><div class="t"><a href="#/basvuru/${a.id}">${esc(a.support_name)}</a><span class="d">${fmtDate(a.created_at)}</span></div>
            ${badge(a.status, a.status_label)}</li>`).join("")}</ul>` : `<p class="empty">Henüz başvurunuz yok.</p>`}
        <div class="card-foot" style="margin-top:auto;padding-top:var(--g-md)"><a class="link-more" href="#/basvurular">Tüm başvurular →</a></div>
      </article>
    </div>`;
}

// ---- Profil -----------------------------------------------------------------
export async function profilePage(main) {
  setTitle("Profil");
  const p = await citizenApi("/profile");
  main.innerHTML = `
    ${wardBanner()}
    <div class="page-head"><div><h1>Kişisel ve engellilik profili</h1><p>Kimlik ve engellilik bilgileri yalnızca kurum personelince değiştirilebilir.</p></div>
      <button class="btn btn-primary" id="edit">İletişim bilgilerini düzenle</button></div>
    <div class="grid grid-2">
      <section class="card"><h2>Kimlik bilgileri</h2><dl class="kv">
        <dt>Ad Soyad</dt><dd>${esc(p.full_name)}</dd>
        <dt>T.C. kimlik no</dt><dd>${esc(p.tc_no)}</dd>
        <dt>Doğum tarihi</dt><dd>${fmtDate(p.birth_date)}</dd>
        <dt>Telefon</dt><dd>${esc(p.phone || "—")}</dd>
        <dt>İl / ilçe</dt><dd>${esc(p.province || "—")} / ${esc(p.district || "—")}</dd>
        <dt>Hane geliri</dt><dd>${fmtMoney(p.household_income)}</dd>
        <dt>Sağlık güvencesi</dt><dd>${insuranceLabel(p.has_health_insurance)}</dd></dl></section>
      <section class="card"><h2>Engellilik bilgileri</h2><dl class="kv">
        <dt>Engel durumu</dt><dd>${esc(p.disability_type || "—")}</dd>
        <dt>Engel oranı</dt><dd>${p.disability_rate != null ? "%" + esc(p.disability_rate) : "—"}</dd>
        <dt>Rapor durumu</dt><dd>${reportStateBlock(p.report_state)}</dd>
        <dt>Rapor bitişi</dt><dd>${p.report ? (p.report.end_date ? fmtDate(p.report.end_date) : "Süresiz") : "—"}</dd></dl></section>
    </div>`;
  $("#edit").addEventListener("click", () => openModal({
    title: "İletişim bilgilerini düzenle",
    body: `<div class="form-grid">
      ${field({ name: "phone", label: "Telefon", type: "tel", value: p.phone, required: true })}
      ${field({ name: "household_income", label: "Aylık hane geliri (TL)", type: "number", value: p.household_income, attrs: 'min="0"' })}
      ${field({ name: "has_health_insurance", label: "Sağlık güvencesi (SGK vb.)", type: "select", value: p.has_health_insurance == null ? "" : String(p.has_health_insurance), options: [["", "Belirtilmemiş"], ["true", "Var"], ["false", "Yok"]] })}
      ${field({ name: "province", label: "İl", type: "select", value: "İzmir", options: ["İzmir"] })}
      ${field({ name: "district", label: "İlçe", type: "select", value: p.district, options: [["", "Seçiniz"], ...IZMIR_DISTRICTS] })}</div>`,
    onSubmit: async (form) => {
      const body = clean(formObject(form), ["household_income"]);
      if (body.has_health_insurance === "" || body.has_health_insurance == null) delete body.has_health_insurance;
      else body.has_health_insurance = body.has_health_insurance === "true";
      await citizenApi("/profile", { method: "PUT", body });
      toast("Bilgiler güncellendi.");
      profilePage(main);
    },
  }));
}

// ---- Rapor ve klinik kontroller ---------------------------------------------
export async function reportsPage(main) {
  setTitle("Rapor ve kontroller");
  const d = await citizenApi("/reports");
  main.innerHTML = `
    ${wardBanner()}
    <div class="page-head"><div><h1>Rapor ve kontrol geçmişi</h1><p>Sağlık kurulu raporlarınız ve önceki klinik kontrolleriniz</p></div></div>
    <h2>Sağlık kurulu raporları</h2>
    ${table({
      columns: [
        { label: "Rapor no", render: (r) => esc(r.report_no || "—") },
        { label: "Hastane", render: (r) => esc(r.hospital || "—") },
        { label: "Oran", render: (r) => (r.disability_rate != null ? "%" + r.disability_rate : "—") },
        { label: "Başlangıç", render: (r) => fmtDate(r.start_date) },
        { label: "Bitiş", render: (r) => (r.end_date ? fmtDate(r.end_date) : "Süresiz") },
        { label: "İbareler", render: (r) => (r.remark_labels.length ? r.remark_labels.map(esc).join("<br>") : "—") },
        { label: "Durum", render: (r) => badge(r.state.code, r.state.label) },
      ],
      rows: d.reports,
      empty: "Rapor kaydı yok.",
    })}
    <h2 class="mt">Önceki kontroller</h2>
    ${table({
      columns: [
        { label: "Tarih", render: (c) => fmtDate(c.check_date) },
        { label: "Klinik", key: "clinic" },
        { label: "Not", render: (c) => esc(c.notes || "—") },
      ],
      rows: d.clinic_checks,
      empty: "Kontrol kaydı yok.",
    })}`;
}

// ---- Hak ve destekler -------------------------------------------------------
export async function supportsPage(main) {
  setTitle("Hak ve destekler");
  const [list, tax] = await Promise.all([citizenApi("/supports"), taxonomy(api)]);
  const state = { prov: "" };
  const card = (s) => `
      <article class="card support-card" aria-labelledby="s-${s.id}">
        <h4 id="s-${s.id}" class="sc-title">${esc(s.name)}</h4>
        <div>${s.info_only ? `<span class="badge b-neutral">${icon("info")}Bilgilendirme</span>`
          : badge(s.eligible ? "onaylandi" : "reddedildi", s.eligible ? "Başvurabilirsiniz" : "Koşullar sağlanmıyor")}</div>
        <p>${esc(s.description)}</p>
        ${supportInfo(s)}
        ${!s.eligible && !s.info_only ? `<ul class="muted" style="margin:0">${s.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}
        <div class="actions">${s.info_only
          ? `<p class="muted">${s.provider === "devlet" ? "Başvuru ilgili kamu kurumuna yapılır; ayrıntılar “Başvuru ve iletişim” bölümündedir." : "Bu hizmet için sistem üzerinden başvuru alınmaz."}</p>`
          : s.has_open_application
            ? `<p class="muted">Bu destek için devam eden başvurunuz var.</p>`
            : `<button class="btn ${s.eligible ? "btn-primary" : ""}" data-apply="${s.id}" ${s.eligible ? "" : "disabled aria-disabled=\"true\""}>Başvur</button>`}</div>
      </article>`;
  main.innerHTML = `
    ${wardBanner()}
    <div class="page-head"><div><h1>Hak ve destekler</h1><p>Devlet ve İzmir Büyükşehir Belediyesi destekleri, türlerine göre. Profilinize göre başvurabileceğiniz İzmir destekleri işaretlenmiştir; nihai karar başvurunun ardından yapılan sosyal değerlendirme ile verilir.</p></div></div>
    <div id="sup-tiles"></div>
    <form class="filters" id="sup-filter" role="search" aria-label="Destek filtreleri">
      ${field({ name: "cat", label: "Destek türü", type: "select", options: [["", "Tüm türler"], ...tax.categories.map((c) => [c.key, c.label])] })}
      <div class="field">${field({ name: "only", label: "Yalnızca başvurabileceklerim", type: "checkbox" })}</div>
    </form>
    <div id="sup-list" aria-live="polite"></div>`;
  const f = $("#sup-filter");
  const go = () => {
    const rows = list.filter((s) => (!state.prov || s.provider === state.prov) && (!f.cat.value || s.category === f.cat.value) && (!f.only.checked || s.eligible));
    $("#sup-tiles").innerHTML = providerTiles(list, tax, state.prov);
    $$("[data-prov]", main).forEach((b) => b.addEventListener("click", () => { state.prov = b.dataset.prov; go(); }));
    $("#sup-list").innerHTML = groupedSupports(rows, tax, card);
    $$("[data-apply]", main).forEach((b) => b.addEventListener("click", () => applyModal(list.find((x) => x.id === Number(b.dataset.apply)))));
  };
  f.addEventListener("change", go);
  go();
}

function applyModal(s) {
  openModal({
    title: `Başvuru: ${s.name}`,
    submitText: "Başvuruyu gönder",
    body: `
      ${s.required_documents ? `<div class="alert alert-info"><div class="alert-msg">${icon("info")}<div><strong>Gerekli belgeler</strong>
        <ol style="margin:.25rem 0 .25rem 1.25rem;padding:0">${docLines(s.required_documents).map((d) => `<li>${esc(d)}</li>`).join("")}</ol>
        Belgeleri başvuruyu oluşturduktan sonra da yükleyebilirsiniz.</div></div></div>` : ""}
      ${field({ name: "citizen_note", label: "Açıklama (isteğe bağlı)", type: "textarea", hint: "İhtiyacınızı kısaca açıklayabilirsiniz." })}
      <div class="mt"></div>
      ${field({ name: "doc_type", label: "Belge türü", hint: "Örn. Engelli sağlık kurulu raporu, talep dilekçesi" })}
      <div class="field mt"><label for="apply-file">Belge (PDF, JPG, PNG – en fazla 10 MB)</label><input type="file" id="apply-file" name="file" accept=".pdf,.jpg,.jpeg,.png"></div>`,
    onSubmit: async (form) => {
      const app = await citizenApi("/applications", { method: "POST", body: { support_id: s.id, citizen_note: form.citizen_note.value.trim() || null } });
      const file = form.file.files[0];
      if (file) {
        const fd = new FormData();
        fd.append("doc_type", form.doc_type.value.trim() || "Belge");
        fd.append("file", file);
        try { await citizenApi(`/applications/${app.id}/documents`, { method: "POST", form: fd }); }
        catch (ex) { toast(`Başvuru oluşturuldu ancak belge yüklenemedi: ${ex.message}`, "warning"); }
      }
      toast(`Başvurunuz alındı. Başvuru numaranız: #${app.id}`);
      location.hash = `#/basvuru/${app.id}`;
    },
  });
}

// ---- Başvurular ---------------------------------------------------------------
export async function applicationsPage(main) {
  setTitle("Başvurular");
  const list = await citizenApi("/applications");
  main.innerHTML = `
    ${wardBanner()}
    <div class="page-head"><div><h1>Başvurularım</h1><p>Tüm başvurularınız ve güncel durumları</p></div>
      <a class="btn btn-primary" href="#/destekler">Yeni başvuru</a></div>
    ${table({
      columns: [
        { label: "No", render: (a) => `<a href="#/basvuru/${a.id}">#${a.id}</a>` },
        { label: "Hak / destek", render: (a) => `<a href="#/basvuru/${a.id}">${esc(a.support_name)}</a>` },
        { label: "Başvuru tarihi", render: (a) => fmtDate(a.created_at) },
        { label: "Durum", render: (a) => badge(a.status, a.status_label) },
        { label: "Açıklama", render: (a) => (["eksik_belge", "reddedildi"].includes(a.status) ? esc(a.last_staff_note) : a.delivery ? badge(a.delivery.status, "Malzeme: " + a.delivery.status_label) : "—") },
      ],
      rows: list,
      empty: "Henüz başvurunuz bulunmuyor.",
    })}`;
}

export async function applicationDetailPage(main, id) {
  setTitle(`Başvuru #${id}`);
  const a = await citizenApi(`/applications/${id}`);
  const canUpload = !["onaylandi", "reddedildi"].includes(a.status);
  main.innerHTML = `
    ${wardBanner()}
    <p><a href="#/basvurular">← Başvurulara dön</a></p>
    <div class="page-head"><div><h1>${esc(a.support_name)}</h1><p>Başvuru #${a.id} • ${fmtDateTime(a.created_at)}</p></div>
      <div>${badge(a.status, a.status_label)}</div></div>
    ${a.status === "eksik_belge" ? alertBox(a.last_staff_note, "warning", "Eksik belge açıklaması") : ""}
    ${a.status === "reddedildi" ? alertBox(a.last_staff_note, "error", "Ret gerekçesi") : ""}
    ${a.status === "onaylandi" ? alertBox(a.last_staff_note || "Başvurunuz onaylandı.", "success", "Başvurunuz onaylandı") : ""}
    <div class="grid grid-2">
      <section class="card" aria-labelledby="hist-h">
        <h2 id="hist-h">Durum geçmişi</h2>
        <ol class="timeline">${a.history.map((h) => `<li>
          <div>${badge(h.status, h.status_label)}</div>
          <time datetime="${esc(h.changed_at)}">${fmtDateTime(h.changed_at)}</time>${h.changed_by ? ` <span class="muted">• ${esc(h.changed_by)}</span>` : ""}
          ${h.note ? `<div class="note">${esc(h.note)}</div>` : ""}</li>`).join("")}</ol>
      </section>
      <div>
        ${a.delivery ? `<section class="card"><h2>Malzeme teslimatı</h2><dl class="kv">
          <dt>Malzeme</dt><dd>${esc(a.delivery.device_name)}</dd>
          <dt>Durum</dt><dd>${badge(a.delivery.status, a.delivery.status_label)}</dd>
          <dt>Kargo firması</dt><dd>${esc(a.delivery.cargo_company || "—")}</dd>
          <dt>Takip no</dt><dd>${esc(a.delivery.tracking_no || "—")}</dd>
          <dt>Kargoya veriliş</dt><dd>${fmtDateTime(a.delivery.shipped_at)}</dd>
          <dt>Teslim</dt><dd>${fmtDateTime(a.delivery.delivered_at)}</dd></dl></section>` : ""}
        <section class="card" aria-labelledby="doc-h">
          <h2 id="doc-h">Belgeler</h2>
          ${a.required_documents ? `<p class="muted" style="margin-bottom:.25rem">Gerekli belgeler:</p><ol class="muted" style="margin-top:0">${docLines(a.required_documents).map((d) => `<li>${esc(d)}</li>`).join("")}</ol>` : ""}
          ${a.documents.length ? `<ul>${a.documents.map((d) => `<li><button class="btn btn-sm" data-doc="${d.id}" data-name="${esc(d.original_name)}">${icon("download")}<span>${esc(d.doc_type)}</span></button>
            <span class="muted">${esc(d.original_name)} • ${fmtDate(d.uploaded_at)}</span></li>`).join("")}</ul>` : `<p class="muted">Henüz belge yüklenmedi.</p>`}
          ${canUpload ? `<form id="up-form" class="mt" novalidate>
            ${field({ name: "doc_type", label: "Belge türü", required: true, hint: "Örn. Kimlik fotokopisi, talep dilekçesi" })}
            <div class="field mt"><label for="up-file">Dosya (PDF, JPG, PNG – en fazla 10 MB) <span class="req" aria-hidden="true">*</span></label>
              <input type="file" id="up-file" name="file" accept=".pdf,.jpg,.jpeg,.png" required aria-required="true"></div>
            <div class="form-error" aria-live="assertive"></div>
            <button class="btn btn-primary mt">Belge yükle</button></form>` : ""}
        </section>
        ${a.citizen_note ? `<section class="card"><h2>Başvuru açıklamanız</h2><p>${esc(a.citizen_note)}</p></section>` : ""}
      </div>
    </div>`;
  $$("[data-doc]", main).forEach((b) => b.addEventListener("click", () => downloadDocument(b.dataset.doc, b.dataset.name).catch((e) => toast(e.message, "error"))));
  const f = $("#up-form");
  if (f) f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error", f);
    if (!f.checkValidity()) { err.innerHTML = alertBox("Belge türü ve dosya seçiniz.", "error"); return; }
    const fd = new FormData();
    fd.append("doc_type", f.doc_type.value.trim());
    fd.append("file", f.file.files[0]);
    try {
      await citizenApi(`/applications/${id}/documents`, { method: "POST", form: fd });
      toast("Belge yüklendi.");
      applicationDetailPage(main, id);
    } catch (ex) { err.innerHTML = alertBox(ex.message, "error"); }
  });
}

// ---- Vasi / yetkili yakın (vatandaşın kendisi) -------------------------------
export async function guardiansPage(main) {
  setTitle("Vasi / yetkili yakın");
  const list = await citizenApi("/guardians");
  main.innerHTML = `
    <div class="page-head"><div><h1>Vasi / yetkili yakın</h1>
      <p>Yakınınız kendi T.C. kimlik numarası ve şifresiyle giriş yaparak hesabınıza erişebilir. Şifrenizi kimseyle paylaşmayın.</p></div>
      <button class="btn btn-primary" id="add">Yetkili yakın ekle</button></div>
    ${alertBox("Eklediğiniz kişinin yetkisi, kurum personelinin ilişki/vasilik belgelerini doğrulamasından sonra aktif olur.", "info")}
    ${table({
      columns: [
        { label: "Ad Soyad", render: (r) => esc(r.guardian.full_name) },
        { label: "T.C.", render: (r) => esc(r.guardian.tc_no) },
        { label: "Yakınlık", key: "relation_type" },
        { label: "Durum", render: (r) => badge(r.status, r.status_label) },
        { label: "Tarih", render: (r) => fmtDate(r.verified_at || r.created_at) },
        { label: "İşlem", render: (r) => (["aktif", "beklemede"].includes(r.status) ? `<button class="btn btn-sm btn-danger" data-revoke="${r.id}">Yetkiyi sona erdir</button>` : "—") },
      ],
      rows: list,
      empty: "Tanımlı vasi veya yetkili yakın yok.",
    })}`;
  $("#add").addEventListener("click", () => openModal({
    title: "Yetkili yakın ekle",
    body: `<div class="form-grid">
      ${field({ name: "tc_no", label: "Yakınınızın T.C. kimlik numarası", required: true, attrs: 'inputmode="numeric" maxlength="11"' })}
      ${field({ name: "relation_type", label: "Yakınlık / temsil ilişkisi", required: true, hint: "Örn. Annesi, Kızı, Yasal vasi" })}
      ${field({ name: "legal_document_ref", label: "Vesayet kararı / belge no (varsa)", full: true })}</div>`,
    onSubmit: async (form) => {
      await citizenApi("/guardians", { method: "POST", body: clean(formObject(form)) });
      toast("Talep oluşturuldu. Kurum doğrulaması bekleniyor.");
      guardiansPage(main);
    },
  }));
  $$("[data-revoke]", main).forEach((b) => b.addEventListener("click", () => openModal({
    title: "Yetkiyi sona erdir",
    body: `<p>Bu kişinin hesabınıza erişimi hemen sona erecektir. Onaylıyor musunuz?</p>`,
    submitText: "Evet, sona erdir",
    onSubmit: async () => {
      await citizenApi(`/guardians/${b.dataset.revoke}/revoke`, { method: "POST" });
      toast("Yetki sona erdirildi.");
      guardiansPage(main);
    },
  })));
}
