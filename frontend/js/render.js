// Dựng toàn bộ trang portfolio từ dữ liệu đã chọn ngôn ngữ. Dùng cho index.html và preview.html.
// Chỉ dùng textContent (không innerHTML với dữ liệu) để nội dung không chèn được mã.

// ---- localize: giống hệt app/i18n.py ở backend (dùng cho trang xem trước) ----
function isCell(v) {
  return v && typeof v === "object" && !Array.isArray(v) && Object.keys(v).length > 0 &&
    Object.keys(v).every(k => k === "vi" || k === "en");
}
function hasContent(v) {
  return typeof v === "string" ? v.trim() !== "" : Array.isArray(v) && v.length > 0;
}
function localize(value, lang) {
  if (!["vi", "en"].includes(lang)) lang = "vi";
  if (Array.isArray(value)) return value.map(x => localize(x, lang));
  if (value && typeof value === "object") {
    if (isCell(value)) {
      for (const code of [lang, "vi", "en"]) if (hasContent(value[code])) return value[code];
      return Array.isArray(value.vi ?? value.en) ? [] : "";
    }
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, localize(v, lang)]));
  }
  return value;
}

// ---- dựng DOM ----
const SKELETON = `
<a class="skip" href="#main" data-t="skipLink"></a>
<nav><div class="wrap">
  <a href="#roles" data-t="navRoles"></a><a href="#featured" data-t="navFeatured"></a><a href="#more" data-t="navMore"></a>
  <a href="#experience" data-t="navExperience"></a><a href="#contact" data-t="navContact"></a>
  <span class="lang" role="group" aria-label="Language"><button type="button" data-lang="vi">VI</button><button type="button" data-lang="en">EN</button></span>
</div></nav>
<header class="hero"><div class="wrap">
  <div class="reveal"><p class="hello" id="hello"></p><h1 id="name"></h1><p class="headline" id="headline"></p><div class="chips" id="chips"></div><div class="btns" id="btns"></div></div>
  <div class="avatar reveal" id="avatar"></div>
</div></header>
<main class="wrap" id="main" tabindex="-1">
  <div class="stats reveal" id="stats"></div>
  <section id="roles"><h2 data-t="rolesTitle"></h2><p class="sub" data-t="rolesSub"></p><div class="tabs" role="tablist" id="tabs"></div><div class="panel" role="tabpanel" id="panel"></div></section>
  <section id="featured"><h2 data-t="featuredTitle"></h2><p class="sub" data-t="featuredSub"></p><div id="feats"></div></section>
  <section id="more"><h2 data-t="moreTitle"></h2><p class="sub" data-t="moreSub"></p><div class="grid" id="minis"></div></section>
  <section id="experience"><h2 data-t="experienceTitle"></h2><p class="sub"></p><div id="jobs"></div><ul id="edu"></ul></section>
  <div class="cta" id="contact"><h2 data-t="ctaTitle"></h2><p data-t="ctaText"></p><div class="btns" id="cta"></div></div>
</main>
<footer class="wrap" id="foot"></footer>`;

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function isSafeUrl(u) { return typeof u === "string" && /^(https?:|mailto:)/i.test(u); }
// Trả null khi địa chỉ không an toàn (vd javascript:) để không dựng thẻ <a> cho nó.
function link(text, href, cls) {
  const internal = typeof href === "string" && href.startsWith("#");
  if (!internal && !isSafeUrl(href)) return null;
  const a = el("a", text, cls);
  a.href = href;
  if (/^https?:/i.test(href)) { a.target = "_blank"; a.rel = "noopener"; }
  return a;
}
function tagsEl(list) { const d = el("div", "", "tags"); (list || []).forEach(x => d.append(el("span", x, "tag"))); return d; }
function listEl(list) { const u = el("ul"); (list || []).forEach(x => u.append(el("li", x))); return u; }

function renderPortfolio(data, root, onLang) {
  const info = data.info || {};
  root.innerHTML = SKELETON; // chuỗi cố định, không chứa dữ liệu người dùng
  const $ = id => root.querySelector("#" + id);
  root.querySelectorAll("[data-t]").forEach(n => { n.textContent = t(n.dataset.t); });
  root.querySelectorAll(".lang button").forEach(b => {
    b.setAttribute("aria-pressed", String(b.dataset.lang === getLang()));
    b.onclick = () => onLang && onLang(b.dataset.lang);
  });

  const name = info.name || "";
  document.title = name + " – " + t("pageTitleSuffix");
  $("hello").textContent = t("hello") + " · " + (info.location || "");
  $("name").textContent = name;
  $("headline").textContent = info.headline || "";
  const directions = data.directions || [];
  directions.forEach(d => $("chips").append(el("span", d.title)));
  [link(t("viewProjects"), "#featured", "btn main"), link(t("github"), info.github, "btn"), link(t("contact"), "#contact", "btn")]
    .forEach(a => a && $("btns").append(a));

  if (info.hasPhoto) { const i = el("img"); i.src = "/api/photo"; i.alt = name; $("avatar").append(i); }
  else $("avatar").append(el("div", name.split(" ").slice(-2).map(w => w[0]).join("")));

  (info.stats || []).forEach(s => { const d = el("div", "", "stat"); d.append(el("b", s.value), el("span", s.label)); $("stats").append(d); });

  function pick(i) {
    const d = directions[i]; if (!d) return;
    const g = el("div", "", "proofs");
    (d.proof || []).forEach((x, k) => { const c = el("div", "", "proof"); c.append(el("b", "0" + (k + 1)), el("span", x)); g.append(c); });
    $("panel").replaceChildren(el("p", d.text), g, tagsEl(d.tags));
    [...$("tabs").children].forEach((b, k) => b.setAttribute("aria-selected", k === i));
  }
  directions.forEach((d, i) => { const b = el("button", d.title); b.setAttribute("role", "tab"); b.onclick = () => pick(i); $("tabs").append(b); });
  pick(0);

  const all = [...(data.intern_projects || []).map(p => ({ ...p, where: t("internWhere") })), ...(data.projects || [])];
  const meta = p => el("div", [p.where, p.role, p.time].filter(Boolean).join(" · "), "meta");
  const go = p => link(p.linkText || t("viewSource"), p.link, "go");
  all.filter(p => p.featured).forEach(p => {
    const c = el("article", "", "feature"), cv = el("div", "", "cover"), b = el("div", "", "body");
    cv.dataset.area = p.area || "";
    (p.cover && p.cover.length ? p.cover : [p.title]).forEach((x, k) => { if (k) cv.append(el("i", "↓")); cv.append(el("span", x)); });
    b.append(meta(p), el("h3", p.title), el("p", p.text), listEl(p.highlights), tagsEl(p.tags));
    const a = go(p); if (a) b.append(a);
    c.append(cv, b); $("feats").append(c);
  });
  all.filter(p => !p.featured).forEach(p => {
    const c = el("article", "", "mini"), d = el("details");
    d.append(el("summary", t("details")), listEl(p.highlights), tagsEl(p.tags));
    c.append(meta(p), el("h3", p.title), el("p", p.text), d);
    const a = go(p); if (a) c.append(a);
    $("minis").append(c);
  });

  (data.experience || []).forEach(j => { const d = el("div", "", "job"); d.append(el("h3", j.title), el("div", j.time + " · " + j.place, "meta"), listEl(j.points)); $("jobs").append(d); });
  (data.education || []).forEach(x => $("edu").append(el("li", x.text)));
  [info.email ? link(t("sendEmail"), "mailto:" + info.email, "btn main") : null, link(t("github"), info.github, "btn")]
    .forEach(a => a && $("cta").append(a));
  $("foot").textContent = name + (info.email ? " · " + info.email : "");
}
