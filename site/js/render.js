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
<div class="progress" id="progress" aria-hidden="true"></div>
<nav><div class="wrap">
  <div class="links"><a href="#featured" data-t="navFeatured"></a><a href="#more" data-t="navMore"></a><a href="#roles" data-t="navRoles"></a>
  <a href="#experience" data-t="navExperience"></a><a href="#contact" data-t="navContact"></a></div>
  <span class="lang" role="group" aria-label="Language"><button type="button" data-lang="vi">VI</button><button type="button" data-lang="en">EN</button></span>
  <button class="theme-toggle" type="button" aria-pressed="false"></button>
</div></nav>
<header class="hero">
  <div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="wrap">
    <div class="reveal">
      <div class="who"><div class="avatar" id="avatar"></div><div><p class="status"><b aria-hidden="true"></b><span data-t="openToWork"></span></p><p class="hello" id="hello"></p></div></div>
      <h1 id="name"></h1><p class="place" id="place"></p><p class="headline" id="headline"></p><ul class="now" id="now"></ul><div class="btns" id="btns"></div>
    </div>
    <aside class="deck" aria-labelledby="deckTitle"><p class="deck-title" id="deckTitle" data-t="deckTitle"></p><ol id="deck"></ol></aside>
    <div class="stats" id="stats"></div>
  </div>
</header>
<main class="wrap" id="main" tabindex="-1">
  <section id="featured"><h2 data-t="featuredTitle"></h2><p class="sub" data-t="featuredSub"></p><div id="feats"></div></section>
  <section id="more"><h2 data-t="moreTitle"></h2><p class="sub" data-t="moreSub"></p><div class="filters" role="group" id="filters"></div><div class="grid" id="minis"></div></section>
  <section id="roles"><h2 data-t="rolesTitle"></h2><p class="sub" data-t="rolesSub"></p><div class="tabs" role="tablist" id="tabs"></div><div class="panel" role="tabpanel" id="panel"></div></section>
  <section id="experience"><h2 data-t="experienceTitle"></h2><p class="sub"></p><div id="jobs"></div><ul id="edu"></ul></section>
  <div class="cta" id="contact"><h2 data-t="ctaTitle"></h2><p data-t="ctaText"></p><div class="btns" id="cta"></div></div>
</main>
<footer class="wrap" id="foot"></footer>`;

// Biểu tượng cố định (không chứa dữ liệu người dùng).
const SVG = d => `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">${d}</svg>`;
const ICON_SUN = SVG('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/>');
const ICON_PIN = SVG('<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>');
const ICON_MOON = SVG('<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>');

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function isSafeUrl(u) { return typeof u === "string" && /^(https?:|mailto:|tel:)/i.test(u); }
// Trả null khi địa chỉ không an toàn (vd javascript:) để không dựng thẻ <a> cho nó.
function link(text, href, cls) {
  const internal = typeof href === "string" && href.startsWith("#");
  if (!internal && !isSafeUrl(href)) return null;
  const a = el("a", text, cls);
  a.href = href;
  if (/^https?:/i.test(href)) { a.target = "_blank"; a.rel = "noopener"; }
  return a;
}
function tagsEl(list, tag = "div") { const d = el(tag, "", "tags"); (list || []).forEach(x => d.append(el("span", x, "tag"))); return d; }
function listEl(list) { const u = el("ul"); (list || []).forEach(x => u.append(el("li", x))); return u; }

const ui = { tab: 0, area: 0 }; // lựa chọn của người xem, giữ lại khi đổi ngôn ngữ
function renderPortfolio(data, root, onLang) {
  const focused = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.lang : null;
  const info = data.info || {};
  root.innerHTML = SKELETON; // chuỗi cố định, không chứa dữ liệu người dùng
  const $ = id => root.querySelector("#" + id);
  root.querySelectorAll("[data-t]").forEach(n => { n.textContent = t(n.dataset.t); });
  root.querySelectorAll(".lang button").forEach(b => {
    b.setAttribute("aria-pressed", String(b.dataset.lang === getLang()));
    b.onclick = () => onLang && onLang(b.dataset.lang);
  });
  const themeButton = root.querySelector(".theme-toggle");
  function syncThemeButton() {
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === "dark"
      : matchMedia("(prefers-color-scheme: dark)").matches;
    const label = dark
      ? (document.documentElement.lang === "en" ? "Switch to light mode" : "Chuyển sang chế độ sáng")
      : (document.documentElement.lang === "en" ? "Switch to dark mode" : "Chuyển sang chế độ tối");
    themeButton.innerHTML = dark ? ICON_SUN : ICON_MOON;
    themeButton.setAttribute("aria-label", label);
    themeButton.title = label;
    themeButton.setAttribute("aria-pressed", String(dark));
  }
  syncThemeButton();
  themeButton.onclick = () => {
    const currentDark = themeButton.getAttribute("aria-pressed") === "true";
    window.setPortfolioTheme(currentDark ? "light" : "dark");
    syncThemeButton();
  };

  const name = info.name || "";
  document.title = name + " – " + t("pageTitleSuffix");
  $("hello").textContent = t("hello");
  if (info.location) { $("place").innerHTML = ICON_PIN; $("place").append(el("span", info.location)); } else $("place").remove();
  $("name").textContent = name;
  $("headline").textContent = info.headline || "";
  (data.experience || []).slice(0, 2).forEach(j => { const li = el("li"); li.append(el("strong", j.title), el("span", j.place)); $("now").append(li); });
  const directions = data.directions || [];
  [link(t("viewProjects"), "#featured", "btn main"), link(t("github"), info.github, "btn"), link(t("contact"), "#contact", "btn")]
    .forEach(a => a && $("btns").append(a));

  if (info.hasPhoto) { const i = el("img"); i.src = "/photo.jpg"; i.alt = name; $("avatar").append(i); }
  else $("avatar").append(el("div", name.split(" ").slice(-2).map(w => w[0]).join("")));

  (info.stats || []).forEach(s => { const d = el("div", "", "stat"); d.append(el("b", s.value), el("span", s.label)); $("stats").append(d); });

  function pick(i) {
    const d = directions[i]; if (!d) return;
    const g = el("div", "", "proofs");
    (d.proof || []).forEach((x, k) => { const c = el("div", "", "proof"); c.append(el("b", "0" + (k + 1)), el("span", x)); g.append(c); });
    const panel = $("panel");
    panel.replaceChildren(el("p", d.text), g, tagsEl(d.tags));
    panel.classList.remove("swap"); void panel.offsetWidth; panel.classList.add("swap"); // phát lại hiệu ứng mờ dần khi đổi tab
    ui.tab = i;
    [...$("tabs").children].forEach((b, k) => { b.setAttribute("aria-selected", k === i); b.tabIndex = k === i ? 0 : -1; });
    panel.setAttribute("aria-labelledby", "tab" + i);
  }
  directions.forEach((d, i) => { const b = el("button", d.title); b.id = "tab" + i; b.type = "button"; b.setAttribute("role", "tab"); b.setAttribute("aria-controls", "panel"); b.onclick = () => pick(i); $("tabs").append(b); });
  $("tabs").onkeydown = e => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const next = (ui.tab + step + directions.length) % directions.length;
    pick(next); $("tabs").children[next].focus();
  };
  pick(directions[ui.tab] ? ui.tab : 0);

  const all = [...(data.intern_projects || []).map(p => ({ ...p, where: t("internWhere") })), ...(data.projects || [])];
  const meta = p => el("div", [p.where, p.role, p.time].filter(Boolean).join(" · "), "meta");
  const go = p => link(p.linkText || t("viewSource"), p.link, "go");
  all.filter(p => p.featured).forEach((p, n) => {
    // Màn hình đầu: tóm tắt việc đã làm, bấm để nhảy xuống đúng dự án.
    const li = el("li"), card = link("", "#p" + n, "deck-card");
    card.append(el("strong", p.title), el("span", p.text || "", "deck-text"), tagsEl((p.tags || []).slice(0, 4), "span"), flowEl(p));
    li.append(card); $("deck").append(li);

    const c = el("article", "", "feature"), cv = el("div", "", "cover"), b = el("div", "", "body");
    c.id = "p" + n;
    // Chỉ nhận ảnh nằm trong thư mục img/ của trang.
    if (/^img\/[\w-]+\.(webp|jpe?g|png)$/.test(p.image || "")) {
      const shot = el("img", "", "shot");
      shot.src = p.image; shot.alt = p.title; shot.loading = "lazy";
      cv.append(shot);
      c.classList.add("has-shot");
    }
    if (!cv.firstChild) cv.append(flowEl(p)); // khung có ảnh thì không cần các bước
    b.append(meta(p), el("h3", p.title), el("p", p.text), listEl(p.highlights), tagsEl(p.tags));
    const a = go(p); if (a) b.append(a);
    c.append(cv, b); $("feats").append(c);
  });
  all.filter(p => !p.featured).forEach(p => {
    const c = el("article", "", "mini"), d = el("details");
    d.append(el("summary", t("details")), listEl(p.highlights), tagsEl(p.tags));
    c.dataset.area = p.area || "";
    c.append(meta(p), el("h3", p.title), el("p", p.text), d);
    const a = go(p); if (a) c.append(a);
    $("minis").append(c);
  });
  setupFilters($("filters"), $("minis"));

  (data.experience || []).forEach(j => { const d = el("div", "", "job"); d.append(el("h3", j.title), el("div", j.time + " · " + j.place, "meta"), listEl(j.points)); $("jobs").append(d); });
  (data.education || []).forEach(x => $("edu").append(el("li", x.text)));
  const contacts = el("ul", "", "contacts");
  [["phone", info.phone, info.phone && "tel:" + info.phone.replace(/\s/g, "")],
   ["email", info.email, info.email && "mailto:" + info.email],
   ["github", info.github && info.github.replace(/^https:\/\//, ""), info.github]].forEach(([key, text, href]) => {
    const a = text && link(text, href);
    if (!a) return;
    const li = el("li");
    li.append(el("span", t(key)), a);
    contacts.append(li);
  });
  $("cta").before(contacts);
  [info.email ? link(t("sendEmail"), "mailto:" + info.email, "btn main") : null, link(t("github"), info.github, "btn")]
    .forEach(a => a && $("cta").append(a));
  $("foot").textContent = name + (info.email ? " · " + info.email : "");
  setupMotion(root);
  setupEffects(root);
  if (focused) root.querySelector('.lang button[data-lang="' + getLang() + '"]').focus({ preventScroll: true });
}

// Các bước của một dự án, vẽ thành chuỗi nút nối nhau.
function flowEl(p) {
  const f = el("span", "", "flow");
  (p.cover && p.cover.length ? p.cover : [p.title]).forEach((x, k) => { const s = el("span", x); s.style.setProperty("--k", k); f.append(s); });
  return f;
}

// Lọc "Dự án khác" theo lĩnh vực.
function setupFilters(bar, grid) {
  const cards = [...grid.children];
  const areas = [...new Set(cards.map(c => c.dataset.area).filter(Boolean))];
  if (areas.length < 2) return;
  bar.setAttribute("aria-label", t("filterLabel"));
  ["", ...areas].forEach((area, index) => {
    const b = el("button", area || t("filterAll"));
    b.type = "button";
    b.setAttribute("aria-pressed", String(!area));
    b.onclick = () => {
      ui.area = index;
      [...bar.children].forEach(x => x.setAttribute("aria-pressed", String(x === b)));
      cards.forEach(c => {
        c.hidden = !!area && c.dataset.area !== area;
        c.classList.remove("rv", "pop-in");
        if (!c.hidden) { void c.offsetWidth; c.classList.add("pop-in"); }
      });
    };
    bar.append(b);
  });
  if (ui.area && bar.children[ui.area]) bar.children[ui.area].click();
}

// ---- hiệu ứng: thanh tiến độ cuộn, số đếm lên, ánh sáng theo chuột ----
let effectCleanups = [];
let counted = false;
function setupEffects(root) {
  effectCleanups.forEach(f => f());
  effectCleanups = [];
  const bar = root.querySelector("#progress");
  const onScroll = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    bar.style.transform = "scaleX(" + (max > 0 ? Math.min(scrollY / max, 1) : 0) + ")";
    const first = root.querySelector("#featured");
    const atTop = first.getBoundingClientRect().top > innerHeight * 0.6;
    const atEnd = max > 0 && scrollY >= max - 2;
    if (atTop || atEnd) root.querySelectorAll(".links a").forEach(a => {
      if (atEnd && a.getAttribute("href") === "#contact") a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  };
  addEventListener("scroll", onScroll, { passive: true });
  effectCleanups.push(() => removeEventListener("scroll", onScroll));
  onScroll();

  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  if (matchMedia("(pointer: fine)").matches) {
    root.querySelectorAll(".deck-card, .feature, .mini, .cta").forEach(card => {
      card.addEventListener("pointermove", e => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mx", e.clientX - r.left + "px");
        card.style.setProperty("--my", e.clientY - r.top + "px");
      });
    });
  }

  // Số đếm lên một lần khi mở trang (đổi ngôn ngữ thì không đếm lại).
  if (counted) return;
  counted = true;
  root.querySelectorAll(".stat b").forEach(b => {
    const final = b.textContent;
    if (!/^\d+$/.test(final)) return;
    const start = performance.now();
    const step = now => {
      const p = Math.min((now - start) / 900, 1);
      b.textContent = p < 1 ? String(Math.round(final * (1 - Math.pow(1 - p, 3)))) : final;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
    setTimeout(() => { b.textContent = final; }, 1200); // tab chạy nền không có khung hình: vẫn hiện số đúng
  });
}

// ---- chuyển động: hiện dần khi cuộn tới + đánh dấu phần đang xem trên menu ----
let motionObservers = [];
function setupMotion(root) {
  motionObservers.forEach(o => o.disconnect());
  motionObservers = [];
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  // Menu: phần nào đang ở giữa màn hình thì gạch chân mục tương ứng.
  const links = [...root.querySelectorAll('nav a[href^="#"]')];
  const spy = new IntersectionObserver(entries => {
    const max = document.documentElement.scrollHeight - innerHeight;
    if (max > 0 && scrollY >= max - 2) return; // cuối trang: giữ mục "Liên hệ" do thanh cuộn đánh dấu
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      links.forEach(a => {
        if (a.getAttribute("href") === "#" + e.target.id) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
    });
  }, { rootMargin: "-40% 0px -55% 0px" });
  root.querySelectorAll("main section[id], main .cta[id]").forEach(s => spy.observe(s));
  motionObservers.push(spy);

  // Hiện dần: chỉ áp cho phần đang nằm dưới màn hình (phần đã thấy thì giữ nguyên, tránh nhấp nháy khi đổi ngôn ngữ).
  const reveal = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); reveal.unobserve(e.target); } });
  }, { rootMargin: "0px 0px -8% 0px" });
  const groups = new Map();
  root.querySelectorAll("section>h2, section>.sub, .tabs, .panel, .feature, .mini, .job, .cta, #edu").forEach(item => {
    if (item.getBoundingClientRect().top < innerHeight * 0.92) return;
    const i = groups.get(item.parentNode) || 0;
    groups.set(item.parentNode, i + 1);
    item.style.setProperty("--d", Math.min(i, 4) * 60 + "ms"); // so le giữa các thẻ cùng nhóm
    item.classList.add("rv");
    reveal.observe(item);
  });
  motionObservers.push(reveal);

  // Bắt kịp: nhảy xa (bấm menu, cuộn thẳng xuống cuối, tải lại giữa trang) làm các thẻ bị bỏ qua không bao giờ "đi vào" màn hình,
  // nên khi cuộn, mọi thẻ đã ở trên hoặc trong màn hình đều được hiện, để cuộn ngược lên không thấy khoảng trống.
  let queued = false;
  const catchUp = () => {
    queued = false;
    root.querySelectorAll(".rv:not(.in)").forEach(x => {
      if (x.getBoundingClientRect().top < innerHeight * 0.92) { x.classList.add("in"); reveal.unobserve(x); }
    });
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(catchUp); } };
  addEventListener("scroll", onScroll, { passive: true });
  motionObservers.push({ disconnect: () => removeEventListener("scroll", onScroll) });
}
