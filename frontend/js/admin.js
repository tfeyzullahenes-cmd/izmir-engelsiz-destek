// Yönetici ekranları
import { api } from "./api.js";
import {
  $, $$, esc, badge, toast, alertBox, field, formObject, clean, openModal, table, pagination,
  fmtDate, fmtDateTime, fmtNum, hbars, setTitle, REPORT_REMARKS,
} from "./ui.js";

const ROLE_OPTS = [["citizen", "Vatandaş"], ["staff", "Personel"], ["admin", "Yönetici"], ["guardian", "Vasi / Yetkili Yakın"]];

export async function overviewPage(main) {
  setTitle("Genel bakış");
  const o = await api("/api/admin/overview");
  const apps = Object.entries(o.applications);
  main.innerHTML = `
    <div class="page-head"><div><h1>Sistem genel bakış</h1><p>Kullanıcılar, başvurular ve kritik uyarılar</p></div></div>
    ${o.pending_guardians ? alertBox(`${o.pending_guardians} vasi/yetkili yakın talebi doğrulama bekliyor.`, "warning") : ""}
    ${o.low_stock.length ? alertBox("Düşük stok: " + o.low_stock.map((s) => `${s.device} (${s.quantity})`).join(", "), "error") : ""}
    <div class="grid grid-4">${Object.entries(o.users).map(([k, v]) => `<div class="card stat"><div class="lbl">${esc(k)}</div><div class="num">${fmtNum(v)}</div></div>`).join("")}</div>
    <div class="grid grid-2">
      <section class="card"><h2>Başvuru durumları</h2>${hbars(apps, { label: (a) => a[0], value: (a) => a[1], title: "Başvuru durumları" })}
        <div class="card-foot"><a class="link-more" href="#/p/basvurular">Başvurulara git →</a></div></section>
      <section class="card"><h2>Son işlemler</h2>
        <ul class="list-tiles">${o.recent_audit.map((a) => `<li><div class="t"><strong>${esc(a.action)}</strong>
          <span class="d">${esc(a.user || "—")} (${esc(a.role || "")}) • ${fmtDateTime(a.created_at)}</span></div></li>`).join("")}</ul>
        <div class="card-foot"><a class="link-more" href="#/a/denetim">Tüm denetim kayıtları →</a></div></section>
    </div>`;
}

// ---- Kullanıcılar -----------------------------------------------------------
const uf = { role: "", q: "", active: "", page: 1 };

export async function usersPage(main) {
  setTitle("Kullanıcılar");
  main.innerHTML = `
    <div class="page-head"><div><h1>Kullanıcı yönetimi</h1><p>Vatandaş, personel, yönetici ve vasi hesapları</p></div>
      <button class="btn btn-primary" id="add-user">Kullanıcı ekle</button></div>
    <form class="filters card" id="uf" role="search">
      ${field({ name: "q", label: "Ad soyad veya T.C.", value: uf.q })}
      ${field({ name: "role", label: "Rol", type: "select", value: uf.role, options: [["", "Tümü"], ...ROLE_OPTS] })}
      ${field({ name: "active", label: "Durum", type: "select", value: uf.active, options: [["", "Tümü"], ["true", "Aktif"], ["false", "Pasif"]] })}
      <button class="btn btn-primary">Filtrele</button></form>
    <div id="u-list" aria-live="polite"></div>`;
  const f = $("#uf");
  f.addEventListener("submit", (e) => { e.preventDefault(); Object.assign(uf, formObject(f), { page: 1 }); load(); });
  $("#add-user").addEventListener("click", () => userModal(null, load));
  async function load() {
    const res = await api("/api/admin/users", { query: uf });
    $("#u-list").innerHTML = table({
      columns: [
        { label: "Ad Soyad", render: (u) => `<strong>${esc(u.full_name)}</strong>${u.title ? `<br><small class="muted">${esc(u.title)}</small>` : ""}` },
        { label: "T.C.", key: "tc_no" },
        { label: "Rol", key: "role_label" },
        { label: "Durum", render: (u) => badge(u.is_active ? "aktif" : "sona_erdi", u.is_active ? "Aktif" : "Pasif") },
        { label: "Son giriş", render: (u) => fmtDateTime(u.last_login_at) },
        { label: "İşlem", render: (u) => `<div class="btn-row">
          ${u.role === "citizen" ? `<a class="btn btn-sm" href="#/p/vatandas/${u.id}">Kayıt</a>` : ""}
          <button class="btn btn-sm" data-edit="${u.id}">Düzenle</button>
          <button class="btn btn-sm" data-pw="${u.id}">Şifre sıfırla</button>
          <button class="btn btn-sm ${u.is_active ? "btn-danger" : ""}" data-toggle="${u.id}">${u.is_active ? "Pasifleştir" : "Aktifleştir"}</button></div>` },
      ],
      rows: res.items,
    }) + pagination(res.total, res.page, res.page_size, (p) => { uf.page = p; load(); });
    const find = (id) => res.items.find((u) => u.id === Number(id));
    $$("[data-edit]").forEach((b) => b.addEventListener("click", () => userModal(find(b.dataset.edit), load)));
    $$("[data-pw]").forEach((b) => b.addEventListener("click", () => {
      const u = find(b.dataset.pw);
      openModal({
        title: `Şifre sıfırla – ${u.full_name}`,
        body: field({ name: "new_password", label: "Yeni geçici şifre", type: "password", required: true, hint: "En az 8 karakter, harf ve rakam", attrs: 'autocomplete="new-password"' }),
        onSubmit: async (form) => { const r = await api(`/api/admin/users/${u.id}/reset-password`, { method: "POST", body: { new_password: form.new_password.value } }); toast(r.message); },
      });
    }));
    $$("[data-toggle]").forEach((b) => b.addEventListener("click", () => {
      const u = find(b.dataset.toggle);
      openModal({
        title: u.is_active ? "Hesabı pasifleştir" : "Hesabı aktifleştir",
        body: `<p><strong>${esc(u.full_name)}</strong> (${esc(u.role_label)}) hesabı ${u.is_active ? "pasifleştirilecek; kullanıcı sisteme giriş yapamayacak." : "yeniden aktifleştirilecek."}</p>`,
        submitText: "Onayla",
        onSubmit: async () => { await api(`/api/admin/users/${u.id}`, { method: "PUT", body: { is_active: !u.is_active } }); toast("Hesap durumu güncellendi."); load(); },
      });
    }));
  }
  await load();
}

function userModal(u, after) {
  const isNew = !u;
  openModal({
    title: isNew ? "Kullanıcı ekle" : `Düzenle – ${u.full_name}`, wide: true,
    body: `<div class="form-grid">
      ${isNew ? field({ name: "tc_no", label: "T.C. kimlik no", required: true, attrs: 'inputmode="numeric" maxlength="11"' }) : ""}
      ${isNew ? field({ name: "role", label: "Rol", type: "select", required: true, options: ROLE_OPTS }) : ""}
      ${field({ name: "first_name", label: "Ad", value: u?.first_name, required: true })}
      ${field({ name: "last_name", label: "Soyad", value: u?.last_name, required: true })}
      ${field({ name: "phone", label: "Telefon", value: u?.phone })}
      ${field({ name: "title", label: "Unvan (personel)", value: u?.title })}
      ${field({ name: "department", label: "Birim (personel)", value: u?.department })}
      ${isNew ? field({ name: "province", label: "İl" }) + field({ name: "district", label: "İlçe (vatandaş)" }) : ""}
      ${isNew ? field({ name: "password", label: "Geçici şifre", type: "password", required: true, hint: "En az 8 karakter, harf ve rakam", attrs: 'autocomplete="new-password"' }) : ""}
    </div>`,
    onSubmit: async (form) => {
      const body = clean(formObject(form));
      if (isNew) await api("/api/admin/users", { method: "POST", body });
      else await api(`/api/admin/users/${u.id}`, { method: "PUT", body });
      toast(isNew ? "Kullanıcı oluşturuldu." : "Kullanıcı güncellendi.");
      after();
    },
  });
}

// ---- Hak ve destekler -------------------------------------------------------
export async function supportsPage(main) {
  setTitle("Hak ve destekler");
  const [rows, devices, meta] = await Promise.all([api("/api/admin/supports"), api("/api/staff/devices"), api("/api/meta")]);
  main.innerHTML = `
    <div class="page-head"><div><h1>Hak ve destek tanımları</h1><p>Vatandaşların başvurabileceği hak ve destekleri yönetin.</p></div>
      <button class="btn btn-primary" id="add">Yeni destek</button></div>
    ${table({ columns: [
      { label: "Ad", render: (s) => `<strong>${esc(s.name)}</strong>${s.device_name ? `<br><small class="muted">Malzeme: ${esc(s.device_name)}</small>` : ""}${s.online_application ? "" : `<br><small class="muted">Yalnızca bilgilendirme</small>`}` },
      { label: "Kurum", render: (s) => `<span class="badge b-neutral">${s.provider === "devlet" ? "Devlet" : "İzmir BB"}</span>` },
      { label: "Tür", key: "category_label" },
      { label: "Koşullar", render: (s) => [s.frequency_text, s.min_disability_rate ? `%${s.min_disability_rate}+` : "", s.required_remark_label ? `İbare: ${s.required_remark_label}` : "",
          s.requires_no_health_insurance ? "Sağlık güvencesi yok" : ""].filter(Boolean).map(esc).join("<br>") || "—" },
      { label: "Başvuru", num: true, render: (s) => fmtNum(s.application_count) },
      { label: "Durum", render: (s) => badge(s.is_active ? "aktif" : "sona_erdi", s.is_active ? "Aktif" : "Pasif") },
      { label: "İşlem", render: (s) => `<div class="btn-row"><button class="btn btn-sm" data-edit="${s.id}">Düzenle</button><button class="btn btn-sm btn-danger" data-del="${s.id}">Kaldır</button></div>` },
    ], rows })}`;
  const form = (s = {}) => `<div class="form-grid">
    ${field({ name: "name", label: "Ad", value: s.name, required: true, full: true })}
    ${field({ name: "provider", label: "Kurum", type: "select", value: s.provider || "izmir", required: true, options: Object.entries(meta.support_providers) })}
    ${field({ name: "category", label: "Destek türü", type: "select", value: s.category, required: true, options: Object.entries(meta.support_categories) })}
    ${field({ name: "device_id", label: "Medikal malzeme (malzeme desteği için)", type: "select", value: s.device_id, options: [["", "—"], ...devices.map((d) => [d.id, d.name])] })}
    ${field({ name: "unit", label: "Hizmeti veren birim", value: s.unit, full: true })}
    ${field({ name: "frequency_text", label: "Veriliş sıklığı (metin)", value: s.frequency_text, hint: "Örn. 5 yılda bir kez, Ayda 2 paket" })}
    ${field({ name: "renewal_months", label: "Yenileme aralığı (ay)", type: "number", value: s.renewal_months, attrs: 'min="1" max="240"', hint: "Sistem bu süre dolmadan yeni başvuruya izin vermez. Yoksa boş bırakın." })}
    ${field({ name: "min_disability_rate", label: "Asgari engel oranı (%)", type: "number", value: s.min_disability_rate ?? 0, required: true, attrs: 'min="0" max="100"', hint: "Şart yoksa 0" })}
    ${field({ name: "required_remark", label: "Raporda aranan ibare", type: "select", value: s.required_remark || "", options: [["", "—"], ...Object.entries(REPORT_REMARKS)] })}
    ${field({ name: "once_only", label: "Yalnızca bir kez verilir", type: "checkbox", value: s.once_only ?? false })}
    ${field({ name: "requires_report", label: "Geçerli engelli sağlık kurulu raporu şart", type: "checkbox", value: s.requires_report ?? true })}
    ${field({ name: "requires_no_health_insurance", label: "Yalnızca sağlık güvencesi olmayanlara", type: "checkbox", value: s.requires_no_health_insurance ?? false })}
    ${field({ name: "online_application", label: "Sistem üzerinden başvuru alınır", type: "checkbox", value: s.online_application ?? true })}
    ${field({ name: "is_active", label: "Aktif (vatandaşlara görünür)", type: "checkbox", value: s.is_active ?? true })}
    ${field({ name: "description", label: "Açıklama", type: "textarea", value: s.description, required: true, full: true })}
    ${field({ name: "required_documents", label: "Gerekli belgeler", type: "textarea", value: s.required_documents, full: true, hint: "Her satıra bir belge yazın." })}
    ${field({ name: "application_info", label: "Başvuru yeri / süreç", type: "textarea", value: s.application_info, full: true })}
    ${field({ name: "contact_info", label: "İletişim", type: "textarea", value: s.contact_info, full: true })}
    ${field({ name: "source_url", label: "Kaynak bağlantısı", type: "url", value: s.source_url, full: true })}</div>`;
  const submit = (id) => async (f) => {
    const body = clean(formObject(f), ["min_disability_rate", "renewal_months", "device_id"]);
    await api(id ? `/api/admin/supports/${id}` : "/api/admin/supports", { method: id ? "PUT" : "POST", body });
    toast("Destek kaydedildi."); supportsPage(main);
  };
  $("#add").addEventListener("click", () => openModal({ title: "Yeni hak / destek", wide: true, body: form(), onSubmit: submit(null) }));
  $$("[data-edit]", main).forEach((b) => b.addEventListener("click", () => {
    const s = rows.find((x) => x.id === Number(b.dataset.edit));
    openModal({ title: "Desteği düzenle", wide: true, body: form(s), onSubmit: submit(s.id) });
  }));
  $$("[data-del]", main).forEach((b) => b.addEventListener("click", () => {
    const s = rows.find((x) => x.id === Number(b.dataset.del));
    openModal({
      title: "Desteği kaldır", submitText: "Kaldır",
      body: `<p><strong>${esc(s.name)}</strong> kaldırılacak.</p>${s.application_count ? alertBox("Bu desteğe ait başvurular olduğu için kayıt silinmez, pasife alınır.", "info") : ""}`,
      onSubmit: async () => { const r = await api(`/api/admin/supports/${s.id}`, { method: "DELETE" }); toast(r.message); supportsPage(main); },
    });
  }));
}

// ---- Denetim kayıtları ------------------------------------------------------
const af = { action: "", role: "", page: 1 };

export async function auditPage(main) {
  setTitle("Denetim kayıtları");
  main.innerHTML = `
    <div class="page-head"><div><h1>Denetim kayıtları</h1><p>Giriş, görüntüleme, durum değişikliği ve yönetici müdahaleleri</p></div></div>
    <form class="filters card" id="af"></form><div id="a-list" aria-live="polite"></div>`;
  async function load() {
    const res = await api("/api/admin/audit-logs", { query: af });
    $("#af").innerHTML = `
      ${field({ name: "action", label: "İşlem", type: "select", value: af.action, options: [["", "Tümü"], ...res.actions] })}
      ${field({ name: "role", label: "Rol", type: "select", value: af.role, options: [["", "Tümü"], ...ROLE_OPTS] })}
      <button class="btn btn-primary">Filtrele</button>`;
    $("#a-list").innerHTML = table({
      columns: [
        { label: "Zaman", render: (a) => `<span class="nowrap">${fmtDateTime(a.created_at)}</span>` },
        { label: "Kullanıcı", render: (a) => `${esc(a.user || "—")}<br><small class="muted">${esc(a.role || "")}</small>` },
        { label: "İşlem", render: (a) => `<strong>${esc(a.action)}</strong>` },
        { label: "Kayıt", render: (a) => (a.entity ? `${esc(a.entity)} #${esc(a.entity_id)}` : "—") },
        { label: "Ayrıntı", render: (a) => `<small>${esc(a.details || "—")}</small>` },
        { label: "IP", render: (a) => esc(a.ip_address || "—") },
      ],
      rows: res.items,
    }) + pagination(res.total, res.page, res.page_size, (p) => { af.page = p; load(); });
  }
  $("#af").addEventListener("submit", (e) => { e.preventDefault(); Object.assign(af, formObject(e.target), { page: 1 }); load(); });
  await load();
  void fmtDate;
}
