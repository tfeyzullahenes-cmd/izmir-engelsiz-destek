// Giriş gerektirmeyen bilgilendirme ekranları: hizmet rehberi ve hizmet merkezleri
import { api, session } from "./api.js";
import { $, $$, esc, badge, field, setTitle, icon, supportInfo, taxonomy, groupedSupports, providerTiles } from "./ui.js";

function backLink() {
  return session.user ? "" : `<p><a href="#/giris">← Giriş sayfasına dön</a></p>`;
}

export async function guidePage(main) {
  setTitle("Hizmet rehberi");
  const [list, tax] = await Promise.all([api("/api/public/supports"), taxonomy(api)]);
  const state = { prov: "", cat: "", q: "" };
  main.innerHTML = `
    ${backLink()}
    <div class="page-head"><div><h1>Engelli hakları ve destekleri rehberi</h1>
      <p>Devletin ve İzmir Büyükşehir Belediyesi'nin engelli vatandaşlara sağladığı destekler, türlerine göre. Bilgiler aile.gov.tr ve izmir.bel.tr sayfalarından alınmıştır.</p></div>
      ${session.user ? "" : `<a class="btn btn-primary" href="#/giris">${icon("login")}<span>Başvuru için giriş yap</span></a>`}</div>
    <div id="g-tiles"></div>
    <form class="filters" id="g-filter" role="search" aria-label="Destek filtreleri">
      ${field({ name: "cat", label: "Destek türü", type: "select", options: [["", "Tüm türler"], ...tax.categories.map((c) => [c.key, c.label])] })}
      ${field({ name: "q", label: "Ara", attrs: 'placeholder="Örn. tekerlekli sandalye, ulaşım"' })}
    </form>
    <div id="g-list" aria-live="polite"></div>`;
  const f = $("#g-filter");
  const card = (s) => `
      <article class="card support-card" aria-labelledby="g-${s.id}">
        <h4 id="g-${s.id}" class="sc-title">${esc(s.name)}</h4>
        <div>${s.online_application ? badge("onaylandi", "Sistem üzerinden başvurulabilir") : `<span class="badge b-neutral">${icon("info")}Bilgilendirme</span>`}</div>
        <p>${esc(s.description)}</p>
        ${supportInfo(s)}
      </article>`;
  const render = () => {
    state.cat = f.cat.value;
    state.q = f.q.value.trim().toLocaleLowerCase("tr");
    const rows = list.filter((s) => (!state.prov || s.provider === state.prov) && (!state.cat || s.category === state.cat)
      && (!state.q || (s.name + " " + s.description + " " + (s.unit || "")).toLocaleLowerCase("tr").includes(state.q)));
    $("#g-tiles").innerHTML = providerTiles(list, tax, state.prov);
    $$("[data-prov]", main).forEach((b) => b.addEventListener("click", () => { state.prov = b.dataset.prov; render(); }));
    $("#g-list").innerHTML = groupedSupports(rows, tax, card);
  };
  f.addEventListener("input", render);
  f.addEventListener("change", render);
  f.addEventListener("submit", (e) => e.preventDefault());
  render();
}

export async function centersPage(main) {
  setTitle("Hizmet merkezleri");
  const list = await api("/api/public/centers");
  const groups = [...new Set(list.map((c) => c.group))];
  main.innerHTML = `
    ${backLink()}
    <div class="page-head"><div><h1>Engelli hizmet merkezleri ve birimleri</h1>
      <p>Bu hizmetlerden yararlanmak için birimleri ziyaret edebilir veya telefonla ulaşabilirsiniz. Kaynak:
        <a href="https://www.izmir.bel.tr/tr/engelli-hizmet-merkezlerimiz/31/307" target="_blank" rel="noopener">izmir.bel.tr<span class="sr-only"> (yeni sekmede açılır)</span></a></p></div></div>
    ${groups.map((g) => {
      const items = list.filter((c) => c.group === g);
      return `<section aria-labelledby="cg-${esc(g)}">
        ${items.length > 1 || items[0].name !== g ? `<h2 id="cg-${esc(g)}">${esc(g)}</h2>` : `<h2 id="cg-${esc(g)}" class="sr-only">${esc(g)}</h2>`}
        <div class="grid grid-2">${items.map((c) => `
          <article class="card support-card">
            <h3>${esc(c.name)}</h3>
            ${c.description ? `<p>${esc(c.description)}</p>` : ""}
            <ul class="conds">
              ${c.address ? `<li>${icon("location_on")}<span>${esc(c.address)}</span></li>` : ""}
              ${c.phone ? `<li>${icon("call")}<span>${c.phone.split("·").map((p) => `<a href="tel:${esc(p.replace(/\s/g, "").trim())}">${esc(p.trim())}</a>`).join(" · ")}</span></li>` : ""}
              ${c.email ? `<li>${icon("mail")}<span><a href="mailto:${esc(c.email)}">${esc(c.email)}</a></span></li>` : ""}
            </ul>
            ${c.how_to ? `<p class="muted">${esc(c.how_to)}</p>` : ""}
          </article>`).join("")}</div></section>`;
    }).join("")}`;
}
