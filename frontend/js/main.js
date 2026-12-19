import { api, session } from "./api.js";
import { $, $$, esc, toast, alertBox, field, formObject, clean, setTitle, loading, icon, IZMIR_DISTRICTS } from "./ui.js";
import * as citizen from "./citizen.js";
import * as staff from "./staff.js";
import * as admin from "./admin.js";
import * as pub from "./public.js";

const main = $("#main");

// ---- Erişilebilirlik ayarları (tarayıcıda hatırlanır) ----------------------
const prefs = (() => { try { return JSON.parse(localStorage.getItem("ed_prefs") || "{}"); } catch { return {}; } })();
function savePrefs() { try { localStorage.setItem("ed_prefs", JSON.stringify(prefs)); } catch { /* yok say */ } }
const prefersDark = () => !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
const isDark = () => (prefs.theme ? prefs.theme === "dark" : prefersDark());
function applyPrefs() {
  const root = document.documentElement;
  root.style.setProperty("--font-scale", prefs.scale || 1);
  root.classList.toggle("dark", isDark());
  $("#theme").setAttribute("aria-pressed", isDark() ? "true" : "false");
  $("#theme-icon").textContent = isDark() ? "light_mode" : "dark_mode";
  $("#theme-label").textContent = isDark() ? "Gündüz modu" : "Gece modu";
}
$("#font-up").addEventListener("click", () => { prefs.scale = Math.min(1.3, +((prefs.scale || 1) + 0.1).toFixed(2)); savePrefs(); applyPrefs(); });
$("#font-down").addEventListener("click", () => { prefs.scale = Math.max(0.9, +((prefs.scale || 1) - 0.1).toFixed(2)); savePrefs(); applyPrefs(); });
$("#theme").addEventListener("click", () => { prefs.theme = isDark() ? "light" : "dark"; savePrefs(); applyPrefs(); });
applyPrefs();

// ---- Menü -------------------------------------------------------------------
const NAV = {
  citizen: [
    ["Vatandaş", [["#/panel", "home", "Ana sayfa"], ["#/destekler", "volunteer_activism", "Hak ve destekler"], ["#/basvurular", "assignment", "Başvurularım"],
      ["#/raporlar", "medical_information", "Rapor ve kontroller"], ["#/profil", "person", "Profilim"], ["#/vasilerim", "supervisor_account", "Vasi / yetkili yakın"], ["#/hesap", "settings", "Hesap ayarları"]]],
  ],
  guardian: [
    ["Vasi", [["#/vasi", "groups", "Yetkili olduğum kişiler"], ["#/hesap", "settings", "Hesap ayarları"]]],
    ["Seçili kişi", [["#/panel", "home", "Ana sayfa"], ["#/destekler", "volunteer_activism", "Hak ve destekler"], ["#/basvurular", "assignment", "Başvurular"],
      ["#/raporlar", "medical_information", "Rapor ve kontroller"], ["#/profil", "person", "Profil"]]],
  ],
  staff: [
    ["Personel", [["#/p/basvurular", "fact_check", "Başvurular"], ["#/p/vatandaslar", "badge", "Vatandaşlar"], ["#/p/vasiler", "verified_user", "Vasi doğrulama"],
      ["#/p/cihazlar", "inventory_2", "Malzeme ve stok"], ["#/p/teslimatlar", "local_shipping", "Teslimatlar"], ["#/p/raporlar", "bar_chart", "Raporlar"]]],
    ["Hesap", [["#/hesap", "settings", "Hesap ayarları"]]],
  ],
};
const INFO = ["Bilgi", [["#/hizmetler", "menu_book", "Hizmet rehberi"], ["#/merkezler", "location_city", "Hizmet merkezleri"]]];
NAV.citizen.push(INFO);
NAV.guardian.push(INFO);
NAV.staff.push(INFO);
NAV.admin = [
  ["Yönetim", [["#/a/genel", "dashboard", "Genel bakış"], ["#/a/kullanicilar", "manage_accounts", "Kullanıcılar"], ["#/a/destekler", "volunteer_activism", "Hak ve destekler"], ["#/a/denetim", "history", "Denetim kayıtları"]]],
  ...NAV.staff,
];

function renderChrome() {
  const u = session.user;
  const nav = $("#side-nav");
  const toggle = $("#menu-toggle");
  if (!u) {
    nav.hidden = true; toggle.hidden = true;
    $("#user-box").innerHTML = "";
    return;
  }
  nav.hidden = false; toggle.hidden = false;
  let hash = location.hash.split("?")[0];
  hash = hash.replace(/^#\/basvuru\/\d+$/, "#/basvurular").replace(/^#\/p\/basvuru\/\d+$/, "#/p/basvurular").replace(/^#\/p\/vatandas\/\d+$/, "#/p/vatandaslar");
  nav.innerHTML = NAV[u.role].map(([group, items]) => {
    if (u.role === "guardian" && group === "Seçili kişi" && !session.ward) return "";
    return `<div class="nav-group" id="ng-${esc(group)}">${esc(group === "Seçili kişi" && session.ward ? session.ward.full_name : group)}</div>
      <ul aria-labelledby="ng-${esc(group)}">${items.map(([href, ico, label]) => {
        return `<li><a href="${href}" ${hash === href ? 'aria-current="page"' : ""}>${icon(ico)}<span>${esc(label)}</span></a></li>`;
      }).join("")}</ul>`;
  }).join("");
  $("#user-box").innerHTML = `<div class="who">${icon("account_circle")}<span>${esc(u.full_name)}<small>${esc(u.role_label)}</small></span></div>
    <button type="button" class="btn" id="logout">${icon("logout")}<span>Çıkış</span></button>`;
  $("#logout").addEventListener("click", logout);
}

$("#menu-toggle").addEventListener("click", () => {
  const nav = $("#side-nav");
  const open = !nav.classList.contains("open");
  nav.classList.toggle("open", open);
  $("#menu-toggle").setAttribute("aria-expanded", String(open));
});
$("#side-nav").addEventListener("click", (e) => {
  if (e.target.closest("a")) { $("#side-nav").classList.remove("open"); $("#menu-toggle").setAttribute("aria-expanded", "false"); }
});

async function logout() {
  try { await api("/api/auth/logout", { method: "POST" }); } catch { /* yok say */ }
  session.clear();
  toast("Güvenli çıkış yapıldı.", "info");
  location.hash = "#/giris";
}

function homeFor(u) {
  if (!u) return "#/giris";
  return { citizen: "#/panel", guardian: "#/vasi", staff: "#/p/basvurular", admin: "#/a/genel" }[u.role];
}

// ---- Giriş / kayıt ---------------------------------------------------------
const DEMO = [
  ["Yönetici", "10000000078", "Admin123"],
  ["Personel", "20000000114", "Personel123"],
  ["Vatandaş", "30000000182", "Vatandas123"],
  ["Vasi", "40000000150", "Vasi1234"],
];

function loginPage() {
  setTitle("Giriş");
  main.innerHTML = `
  <div class="auth-wrap">
    <section class="auth-hero" aria-labelledby="hero-title">
      <p class="hero-kicker">İzmir Büyükşehir Belediyesi engelli hizmetleri</p>
      <h1 id="hero-title">Medikal malzeme ve destek başvurularınız tek yerde</h1>
      <ul>
        <li>${icon("volunteer_activism")}<span>Yararlanabileceğiniz destekleri, şartlarını ve gerekli belgeleri görün</span></li>
        <li>${icon("timeline")}<span>Başvurunuzun hangi aşamada olduğunu takip edin</span></li>
        <li>${icon("notifications")}<span>Eksik belge bildirimlerini anında görün</span></li>
        <li>${icon("event_available")}<span>Sağlık kurulu raporunuzun bitiş tarihini kaçırmayın</span></li>
      </ul>
      <p>Vasi veya yetkili yakınlar kendi T.C. kimlik numaralarıyla giriş yaparak yetkilendirildikleri kişinin işlemlerini yürütebilir.</p>
      <div class="btn-row hero-links">
        <a class="btn" href="#/hizmetler">${icon("menu_book")}<span>Hizmet rehberi</span></a>
        <a class="btn" href="#/merkezler">${icon("location_city")}<span>Hizmet merkezleri</span></a>
      </div>
    </section>
    <section class="card" aria-labelledby="login-title">
      <div class="login-brand"><img src="static/img/logo-mark.png" alt="" width="72" height="72">
        <div><p class="ized" lang="tr">İZED</p><p class="ized-sub">İzmir Engelsiz Destek</p></div></div>
      <h2 id="login-title">Giriş yap</h2>
      <form id="login-form" novalidate>
        ${field({ name: "tc_no", label: "T.C. kimlik numarası", required: true, attrs: 'inputmode="numeric" autocomplete="username" maxlength="11" pattern="[1-9][0-9]{10}"', hint: "11 haneli T.C. kimlik numaranız" })}
        <div class="mt"></div>
        ${field({ name: "password", label: "Şifre", type: "password", required: true, attrs: 'autocomplete="current-password"' })}
        <div class="form-error" aria-live="assertive"></div>
        <div class="btn-row mt"><button class="btn btn-primary" type="submit">${icon("login")}<span>Giriş yap</span></button>
          <a class="btn" href="#/kayit">Yeni hesap oluştur</a></div>
      </form>
      <details class="mt demo-accounts">
        <summary><strong>Demo hesaplar</strong> (yalnızca deneme ortamı)</summary>
        <p class="muted">Bir hesaba tıklayarak bilgileri forma doldurabilirsiniz.</p>
        <div class="btn-row">${DEMO.map(([r, t, p]) => `<button type="button" class="btn btn-sm" data-tc="${t}" data-pw="${p}">${esc(r)}</button>`).join("")}</div>
      </details>
    </section>
  </div>`;
  const form = $("#login-form");
  $$("[data-tc]").forEach((b) => b.addEventListener("click", () => {
    form.tc_no.value = b.dataset.tc; form.password.value = b.dataset.pw; form.querySelector("button[type=submit]").focus();
  }));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error", form);
    err.innerHTML = "";
    const data = formObject(form);
    if (!/^[1-9]\d{10}$/.test(data.tc_no)) { err.innerHTML = alertBox("T.C. kimlik numarası 11 haneli olmalıdır.", "error"); form.tc_no.focus(); return; }
    if (!data.password) { err.innerHTML = alertBox("Şifrenizi giriniz.", "error"); form.password.focus(); return; }
    try {
      const res = await api("/api/auth/login", { method: "POST", body: data });
      session.set(res.access_token, res.user);
      toast(`Hoş geldiniz, ${res.user.first_name}.`);
      location.hash = homeFor(res.user);
    } catch (ex) {
      err.innerHTML = alertBox(ex.message, "error");
    }
  });
}

function registerPage() {
  setTitle("Kayıt ol");
  main.innerHTML = `
  <div class="page-head"><div><h1>Vatandaş kaydı</h1><p>Profilinizi oluşturun. <span class="req">*</span> ile işaretli alanlar zorunludur.</p></div></div>
  <form id="reg-form" class="card" novalidate>
    <h2>Kimlik ve giriş bilgileri</h2>
    <div class="form-grid">
      ${field({ name: "first_name", label: "Ad", required: true, attrs: 'autocomplete="given-name"' })}
      ${field({ name: "last_name", label: "Soyad", required: true, attrs: 'autocomplete="family-name"' })}
      ${field({ name: "tc_no", label: "T.C. kimlik numarası", required: true, attrs: 'inputmode="numeric" maxlength="11" autocomplete="username"' })}
      ${field({ name: "birth_date", label: "Doğum tarihi", type: "date", required: true, attrs: 'autocomplete="bday"' })}
      ${field({ name: "password", label: "Şifre", type: "password", required: true, hint: "En az 8 karakter, en az bir harf ve bir rakam", attrs: 'autocomplete="new-password"' })}
      ${field({ name: "password2", label: "Şifre (tekrar)", type: "password", required: true, attrs: 'autocomplete="new-password"' })}
      ${field({ name: "phone", label: "İletişim telefonu", type: "tel", required: true, attrs: 'autocomplete="tel" placeholder="05xx xxx xx xx"' })}
      ${field({ name: "household_income", label: "Aylık hane geliri (TL)", type: "number", required: true, attrs: 'min="0" step="100" inputmode="numeric"' })}
      ${field({ name: "province", label: "İl", type: "select", required: true, options: ["İzmir"], hint: "Bu portal İzmir'de ikamet eden vatandaşlara yöneliktir." })}
      ${field({ name: "district", label: "İlçe", type: "select", required: true, options: [["", "Seçiniz"], ...IZMIR_DISTRICTS] })}
    </div>
    <h2 class="mt">Engellilik ve rapor bilgileri</h2>
    <div class="form-grid">
      ${field({ name: "disability_type", label: "Engel durumu", type: "select", required: true, options: [["", "Seçiniz"], "Ortopedik engel", "Görme engeli", "İşitme engeli", "Dil ve konuşma engeli", "Zihinsel engel", "Ruhsal ve duygusal engel", "Kronik hastalık", "Çoklu engel"] })}
      ${field({ name: "disability_rate", label: "Engel oranı (%)", type: "number", required: true, attrs: 'min="0" max="100" inputmode="numeric"' })}
      ${field({ name: "report_start_date", label: "Sağlık kurulu raporu başlangıç tarihi", type: "date", required: true })}
      ${field({ name: "report_end_date", label: "Sağlık kurulu raporu bitiş tarihi", type: "date", hint: "Süresiz raporlarda boş bırakınız." })}
      ${field({ name: "has_health_insurance", label: "Sağlık güvenceniz (SGK vb.) var mı?", type: "select", required: true, options: [["", "Seçiniz"], ["true", "Var"], ["false", "Yok"]], hint: "Yetişkin hasta bezi desteği sağlık güvencesi bulunmayanlara verilir." })}
      ${field({ name: "kvkk_consent", label: "Kişisel verilerimin 6698 sayılı KVKK kapsamında başvurularımın değerlendirilmesi amacıyla işlenmesine ilişkin aydınlatma metnini okudum.", type: "checkbox", required: true, full: true })}
    </div>
    <div class="form-error" aria-live="assertive"></div>
    <div class="btn-row mt"><button class="btn btn-primary" type="submit">Kaydı tamamla</button><a href="#/giris" class="btn">Girişe dön</a></div>
  </form>`;
  const form = $("#reg-form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error", form);
    err.innerHTML = "";
    if (!form.checkValidity()) {
      const bad = form.querySelector(":invalid");
      const lbl = bad && form.querySelector(`label[for="${bad.id}"]`);
      err.innerHTML = alertBox(`Lütfen "${lbl ? lbl.textContent.replace("*", "").trim() : "zorunlu alanları"}" alanını kontrol edin.`, "error");
      bad && bad.focus();
      return;
    }
    const d = clean(formObject(form), ["household_income", "disability_rate"]);
    if (d.password !== d.password2) { err.innerHTML = alertBox("Şifreler birbiriyle uyuşmuyor.", "error"); form.password2.focus(); return; }
    delete d.password2;
    d.has_health_insurance = d.has_health_insurance === "true";
    try {
      const res = await api("/api/auth/register", { method: "POST", body: d });
      session.set(res.access_token, res.user);
      toast("Kaydınız oluşturuldu. Hoş geldiniz!");
      location.hash = "#/panel";
    } catch (ex) {
      err.innerHTML = alertBox(ex.message, "error");
      err.scrollIntoView({ block: "center" });
    }
  });
}

// ---- Hesap ayarları (tüm roller) --------------------------------------------
async function accountPage() {
  setTitle("Hesap ayarları");
  const me = await api("/api/auth/me");
  session.setUser({ ...session.user, ...me });
  let rels = [];
  if (me.role === "guardian") rels = await api("/api/guardian/relationships");
  main.innerHTML = `
    <div class="page-head"><div><h1>Hesap ayarları</h1><p>${esc(me.full_name)} • ${esc(me.role_label)}</p></div></div>
    <div class="grid grid-2">
      <form id="phone-form" class="card" novalidate>
        <h2>İletişim bilgisi</h2>
        ${field({ name: "phone", label: "Telefon numarası", type: "tel", value: me.phone || "", required: true })}
        <div class="btn-row mt"><button class="btn btn-primary">Telefonu güncelle</button></div>
      </form>
      <form id="pw-form" class="card" novalidate>
        <h2>Şifre değiştir</h2>
        ${field({ name: "current_password", label: "Mevcut şifre", type: "password", required: true, attrs: 'autocomplete="current-password"' })}
        <div class="mt"></div>
        ${field({ name: "new_password", label: "Yeni şifre", type: "password", required: true, hint: "En az 8 karakter, harf ve rakam içermeli", attrs: 'autocomplete="new-password"' })}
        <div class="btn-row mt"><button class="btn btn-primary">Şifreyi değiştir</button></div>
      </form>
    </div>
    ${me.role === "guardian" ? `<section class="card"><h2>Yakınlık bilgilerim</h2>
      <p class="muted">Yetkilendirildiğiniz kişilerle yakınlık durumunuzu güncelleyebilirsiniz. Yetkinin kendisi kurum tarafından doğrulanır.</p>
      ${rels.map((r) => `<form class="rel-form btn-row" data-id="${r.id}" style="align-items:flex-end;margin-bottom:.75rem">
        <div style="flex:1;min-width:200px">${field({ name: "relation_type", label: `${r.citizen.full_name} ile yakınlık (${r.status_label})`, value: r.relation_type, required: true })}</div>
        <button class="btn">Kaydet</button></form>`).join("") || '<p class="empty">Kayıt yok.</p>'}
    </section>` : ""}`;
  $("#phone-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try { const r = await api("/api/account/phone", { method: "PUT", body: { phone: e.target.phone.value.trim() } }); toast(r.message); }
    catch (ex) { toast(ex.message, "error"); }
  });
  $("#pw-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try { const r = await api("/api/auth/change-password", { method: "POST", body: formObject(e.target) }); toast(r.message); e.target.reset(); }
    catch (ex) { toast(ex.message, "error"); }
  });
  $$(".rel-form").forEach((f) => f.addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await api(`/api/guardian/relationships/${f.dataset.id}`, { method: "PUT", body: { relation_type: f.relation_type.value.trim() } }); toast("Yakınlık bilgisi güncellendi."); }
    catch (ex) { toast(ex.message, "error"); }
  }));
}

// ---- Yönlendirici -----------------------------------------------------------
const ROUTES = [
  [/^#\/hizmetler$/, "*", pub.guidePage],
  [/^#\/merkezler$/, "*", pub.centersPage],
  [/^#\/giris$/, null, loginPage],
  [/^#\/kayit$/, null, registerPage],
  [/^#\/hesap$/, ["citizen", "guardian", "staff", "admin"], accountPage],
  [/^#\/vasi$/, ["guardian"], citizen.wardsPage],
  [/^#\/panel$/, ["citizen", "guardian"], citizen.dashboardPage],
  [/^#\/profil$/, ["citizen", "guardian"], citizen.profilePage],
  [/^#\/raporlar$/, ["citizen", "guardian"], citizen.reportsPage],
  [/^#\/destekler$/, ["citizen", "guardian"], citizen.supportsPage],
  [/^#\/basvurular$/, ["citizen", "guardian"], citizen.applicationsPage],
  [/^#\/basvuru\/(\d+)$/, ["citizen", "guardian"], citizen.applicationDetailPage],
  [/^#\/vasilerim$/, ["citizen"], citizen.guardiansPage],
  [/^#\/p\/basvurular$/, ["staff", "admin"], staff.applicationsPage],
  [/^#\/p\/basvuru\/(\d+)$/, ["staff", "admin"], staff.applicationDetailPage],
  [/^#\/p\/vatandaslar$/, ["staff", "admin"], staff.citizensPage],
  [/^#\/p\/vatandas\/(\d+)$/, ["staff", "admin"], staff.citizenDetailPage],
  [/^#\/p\/vasiler$/, ["staff", "admin"], staff.guardiansPage],
  [/^#\/p\/cihazlar$/, ["staff", "admin"], staff.devicesPage],
  [/^#\/p\/teslimatlar$/, ["staff", "admin"], staff.deliveriesPage],
  [/^#\/p\/raporlar$/, ["staff", "admin"], staff.reportsPage],
  [/^#\/a\/genel$/, ["admin"], admin.overviewPage],
  [/^#\/a\/kullanicilar$/, ["admin"], admin.usersPage],
  [/^#\/a\/destekler$/, ["admin"], admin.supportsPage],
  [/^#\/a\/denetim$/, ["admin"], admin.auditPage],
];

async function router() {
  const hash = location.hash.split("?")[0] || "#/";
  const u = session.user;
  if (hash === "#/" || hash === "") { location.replace(homeFor(u)); return; }
  const route = ROUTES.find(([re]) => re.test(hash));
  renderChrome();
  if (!route) { main.innerHTML = `<div class="card"><h1>Sayfa bulunamadı</h1><a href="#/">Ana sayfaya dön</a></div>`; return; }
  let [re, roles, page] = route;
  if (roles === "*") roles = u ? [u.role] : undefined;  // herkese açık sayfa
  if (roles === undefined) roles = false;
  if (roles && !u) { location.replace("#/giris"); return; }
  if (roles === null && u) { location.replace(homeFor(u)); return; }
  if (roles && !roles.includes(u.role)) {
    main.innerHTML = `<div class="card">${alertBox("Bu sayfayı görüntüleme yetkiniz yok.", "error")}<a href="${homeFor(u)}">Ana sayfaya dön</a></div>`;
    return;
  }
  if (u && u.role === "guardian" && roles && !roles.includes("staff") && !["#/vasi", "#/hesap", "#/hizmetler", "#/merkezler"].includes(hash) && !session.ward) {
    location.replace("#/vasi");
    return;
  }
  loading(main);
  try {
    await page(main, ...hash.match(re).slice(1));
  } catch (ex) {
    main.innerHTML = `<div class="card">${alertBox(ex.message || "Beklenmeyen bir hata oluştu.", "error")}</div>`;
  }
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", router);
window.addEventListener("ed:navigate", router);
router();
