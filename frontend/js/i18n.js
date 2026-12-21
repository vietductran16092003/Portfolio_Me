// Chọn ngôn ngữ (vi | en) và tra chữ giao diện trong ui.json.
const LANGS = ["vi", "en"];
let UI = { vi: {}, en: {} };
let currentLang = "vi";

async function loadUi() {
  UI = await (await fetch("/js/ui.json")).json();
}

// Thứ tự ưu tiên: ?lang= -> lựa chọn đã lưu -> ngôn ngữ trình duyệt -> vi
function getLang() {
  const q = new URLSearchParams(location.search).get("lang");
  if (LANGS.includes(q)) return (currentLang = q);
  try {
    const saved = localStorage.getItem("lang");
    if (LANGS.includes(saved)) return (currentLang = saved);
  } catch (e) { /* localStorage có thể bị chặn */ }
  currentLang = (navigator.language || "").toLowerCase().startsWith("vi") ? "vi" : "en";
  return currentLang;
}

function setLang(lang) {
  if (!LANGS.includes(lang)) lang = "vi";
  currentLang = lang;
  try { localStorage.setItem("lang", lang); } catch (e) { /* bỏ qua */ }
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.replaceState(null, "", url);
  document.documentElement.lang = lang;
}

// Thiếu khoá tiếng Anh thì lùi về tiếng Việt, thiếu cả hai thì trả chính khoá.
function t(key) {
  return (UI[currentLang] && UI[currentLang][key]) || (UI.vi && UI.vi[key]) || key;
}
