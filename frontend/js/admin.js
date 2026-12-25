// Trang quản lý nội dung. Dữ liệu thô (đủ hai ngôn ngữ) nằm trong `content` và được sửa trực tiếp
// khi gõ; bấm Lưu thì gửi lên API. Muốn thêm một trường cho dự án: thêm một dòng vào PROJECT_FIELDS.

// Kiểu trường: cell = ô chữ song ngữ, cells = danh sách chữ song ngữ (mỗi dòng một ý),
// list = danh sách thường (không dịch), plain = một ô chữ không dịch, bool = đúng/sai.
const PROJECT_FIELDS = [
  ["title", "Tên", "cell"], ["time", "Thời gian", "cell"], ["area", "Lĩnh vực", "cell"], ["role", "Vai trò", "cell"],
  ["text", "Mô tả", "cell", true], ["highlights", "Điểm chính", "cells"], ["cover", "Chữ trong khung quy trình", "cells"],
  ["tags", "Công nghệ / từ khoá (không dịch)", "list"], ["link", "Link (để trống nếu không có)", "plain"],
  ["linkText", "Chữ trên link", "cell"], ["featured", "Hiện ở mục Dự án nổi bật", "bool"],
];
const KINDS = [
  { kind: "direction", group: "directions", title: "Vị trí ứng tuyển", main: "title", fields: [
    ["title", "Tên vị trí", "cell"], ["text", "Mô tả", "cell", true], ["tags", "Công nghệ / từ khoá (không dịch)", "list"], ["proof", "Việc đã làm", "cells"]] },
  { kind: "intern_project", group: "intern_projects", title: "Dự án khi thực tập", main: "title", fields: PROJECT_FIELDS },
  { kind: "project", group: "projects", title: "Dự án khác (cá nhân, học tập, khách hàng)", main: "title", fields: PROJECT_FIELDS },
  { kind: "experience", group: "experience", title: "Kinh nghiệm", main: "title", fields: [
    ["time", "Thời gian", "cell"], ["title", "Chức danh", "cell"], ["place", "Nơi làm việc", "cell"], ["points", "Công việc", "cells"]] },
  { kind: "education", group: "education", title: "Học vấn, chứng chỉ", main: "text", fields: [["text", "Nội dung", "cell"]] },
];
const EMPTY = { cell: () => ({ vi: "", en: "" }), cells: () => ({ vi: [], en: [] }), list: () => [], plain: () => "", bool: () => false };

let content = null;
const open = new Set(); // các mục đang mở, giữ nguyên khi dựng lại

function h(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
}
function btn(text, fn, cls) {
  const b = h("button", cls || "", text);
  b.type = "button";
  b.onclick = fn;
  return b;
}
function flash(text, ok = true) {
  const m = document.getElementById("msg");
  m.textContent = text;
  m.className = ok ? "ok" : "bad";
  m.style.display = "block";
  clearTimeout(flash.t);
  flash.t = setTimeout(() => { m.style.display = "none"; }, 4000);
}
function showError(e) {
  flash(e.errors ? e.errors.join(" · ") : "Có lỗi xảy ra", false);
}
const lines = v => v.split("\n").map(s => s.trim()).filter(Boolean);

// ---- các ô nhập ----
function control(long) {
  const e = h(long ? "textarea" : "input");
  if (long) e.rows = 3; else e.type = "text";
  return e;
}
function fieldBox(label) {
  const box = h("div", "field");
  box.append(h("div", "lbl", label));
  return box;
}
function cellField(obj, key, label, long, asLines) {
  const c = obj[key] = (obj[key] && typeof obj[key] === "object" && !Array.isArray(obj[key])) ? obj[key] : (asLines ? EMPTY.cells() : EMPTY.cell());
  const box = fieldBox(label + (asLines ? " (mỗi dòng một ý)" : ""));
  const pair = h("div", "pair"), warn = h("small", "warn");
  const missing = () => asLines ? (c.vi || []).length > 0 && !(c.en || []).length : String(c.vi || "").trim() && !String(c.en || "").trim();
  const update = () => { warn.textContent = missing() ? "Thiếu bản English — trang sẽ hiện bản tiếng Việt" : ""; };
  ["vi", "en"].forEach(lang => {
    const i = control(long || asLines);
    if (asLines) i.rows = Math.max(3, (c[lang] || []).length + 1);
    i.value = asLines ? (c[lang] || []).join("\n") : (c[lang] || "");
    i.placeholder = lang === "vi" ? "Tiếng Việt" : "English";
    i.oninput = () => { c[lang] = asLines ? lines(i.value) : i.value; update(); };
    pair.append(i);
  });
  update();
  box.append(pair, warn);
  return box;
}
function plainField(obj, key, label) {
  const box = fieldBox(label), i = control(false);
  i.value = obj[key] || "";
  i.oninput = () => { obj[key] = i.value; };
  box.append(i);
  return box;
}
function listField(obj, key, label) {
  const box = fieldBox(label + " (mỗi dòng một ý)"), i = control(true);
  obj[key] = Array.isArray(obj[key]) ? obj[key] : [];
  i.value = obj[key].join("\n");
  i.oninput = () => { obj[key] = lines(i.value); };
  box.append(i);
  return box;
}
function boolField(obj, key, label) {
  const box = h("div", "field"), l = h("label"), c = h("input");
  c.type = "checkbox";
  c.checked = !!obj[key];
  c.onchange = () => { obj[key] = c.checked; };
  l.append(c, " " + label);
  box.append(l);
  return box;
}
function field(obj, [key, label, type, long]) {
  if (type === "cell") return cellField(obj, key, label, long, false);
  if (type === "cells") return cellField(obj, key, label, true, true);
  if (type === "list") return listField(obj, key, label);
  if (type === "bool") return boolField(obj, key, label);
  return plainField(obj, key, label);
}

// ---- khung chứa có thể thu gọn, nhớ trạng thái mở ----
function group(id, title) {
  const d = h("details");
  d.open = open.has(id);
  d.ontoggle = () => { d.open ? open.add(id) : open.delete(id); };
  d.append(h("summary", "", title));
  return d;
}
const itemLabel = (it, main) => (it[main] && (it[main].vi || it[main].en)) || "(mục mới)";

function itemEditor(spec, item) {
  const d = group("i" + item.id, itemLabel(item, spec.main));
  spec.fields.forEach(f => d.append(field(item, f)));
  const tools = h("div", "tools");
  tools.append(
    btn("Lưu", async () => {
      try {
        await api("PUT", "/api/admin/items/" + item.id, item);
        d.querySelector("summary").textContent = itemLabel(item, spec.main);
        flash("Đã lưu — trang công khai đã cập nhật");
      } catch (e) { showError(e); }
    }, "main"),
    btn("↑ Lên", () => move(item.id, "up")),
    btn("↓ Xuống", () => move(item.id, "down")),
    btn("Xoá mục này", async () => {
      if (!confirm("Xoá mục này?")) return;
      try {
        await api("DELETE", "/api/admin/items/" + item.id);
        const { arr, index } = locate(item.id);
        arr.splice(index, 1);
        open.delete("i" + item.id);
        render(); // dựng lại từ `content` để giữ nguyên chỉnh sửa dở ở các mục khác
        flash("Đã xoá");
      } catch (e) { showError(e); }
    }, "danger"),
  );
  d.append(tools);
  return d;
}

// Tìm mảng chứa mục có id này trong `content`.
function locate(id) {
  for (const spec of KINDS) {
    const arr = content[spec.group], index = arr.findIndex(x => x.id === id);
    if (index >= 0) return { arr, index };
  }
}

// Đổi thứ tự ngay trên `content` (không tải lại từ server) để không mất chỉnh sửa chưa lưu.
async function move(id, direction) {
  try {
    await api("POST", `/api/admin/items/${id}/move`, { direction });
    const { arr, index } = locate(id);
    const j = direction === "up" ? index - 1 : index + 1;
    if (j >= 0 && j < arr.length) [arr[index], arr[j]] = [arr[j], arr[index]];
    render();
  } catch (e) { showError(e); }
}

function groupEditor(spec) {
  const arr = content[spec.group];
  const g = group("g" + spec.kind, `${spec.title} (${arr.length})`);
  arr.forEach(item => g.append(itemEditor(spec, item)));
  g.append(btn("+ Thêm mục", async () => {
    const blank = {};
    spec.fields.forEach(([k, , type]) => { blank[k] = EMPTY[type](); });
    blank[spec.main].vi = "(mục mới)";
    try {
      const { id } = await api("POST", "/api/admin/items/" + spec.kind, blank);
      open.add("g" + spec.kind); open.add("i" + id);
      content[spec.group].push({ id, ...blank });
      render();
    } catch (e) { showError(e); }
  }, "add"));
  return g;
}

function infoEditor() {
  const info = content.info;
  info.stats = Array.isArray(info.stats) ? info.stats : [];
  const g = group("info", "Thông tin chung");
  [["name", "Họ tên", "plain"], ["email", "Email", "plain"], ["phone", "Số điện thoại", "plain"], ["github", "Link GitHub", "plain"],
   ["location", "Nơi ở", "cell"], ["headline", "Câu giới thiệu lớn đầu trang", "cell", true]].forEach(f => g.append(field(info, f)));
  info.stats.forEach((s, i) => {
    g.append(plainField(s, "value", `Ô số ${i + 1}: con số`), cellField(s, "label", `Ô số ${i + 1}: chú thích`, false, false));
  });
  g.append(photoEditor());
  g.append(btn("Lưu thông tin chung", async () => {
    try { await api("PUT", "/api/admin/info", info); flash("Đã lưu — trang công khai đã cập nhật"); }
    catch (e) { showError(e); }
  }, "main"));
  return g;
}

function photoEditor() {
  const box = h("div", "field photo");
  box.append(h("div", "lbl", "Ảnh chân dung (JPG, PNG hoặc WebP, tối đa 2 MB)"));
  if (content.info.hasPhoto) {
    const img = h("img");
    img.src = "/api/photo?t=" + Date.now();
    img.alt = "Ảnh hiện tại";
    box.append(img, btn("Xoá ảnh", async () => {
      try { await api("DELETE", "/api/admin/photo"); content.info.hasPhoto = false; render(); flash("Đã xoá ảnh"); } catch (e) { showError(e); }
    }));
  }
  const f = h("input");
  f.type = "file";
  f.accept = "image/jpeg,image/png,image/webp";
  f.onchange = async () => {
    if (!f.files[0]) return;
    const fd = new FormData();
    fd.append("file", f.files[0]);
    try { await api("POST", "/api/admin/photo", fd); content.info.hasPhoto = true; render(); flash("Đã tải ảnh lên"); }
    catch (e) { showError(e); f.value = ""; }
  };
  box.append(f);
  return box;
}

function render() {
  const form = document.getElementById("form");
  form.replaceChildren(infoEditor(), ...KINDS.map(groupEditor));
}

async function load() {
  content = await api("GET", "/api/admin/content");
  render();
}

function preview(lang) {
  try { localStorage.setItem("preview", JSON.stringify(content)); } catch (e) { flash("Trình duyệt chặn lưu bản nháp", false); return; }
  window.open("/preview.html?lang=" + lang, "_blank");
}

document.getElementById("prevVi").onclick = () => preview("vi");
document.getElementById("prevEn").onclick = () => preview("en");
document.getElementById("logout").onclick = async () => { await api("POST", "/api/logout"); location.href = "/login.html"; };
load().catch(showError);
