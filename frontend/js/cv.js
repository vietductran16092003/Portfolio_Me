// Trang kho CV. Mọi dữ liệu đưa vào trang bằng textContent/.value (không innerHTML).
const BASE = "/api/admin/cv";
const $ = id => document.getElementById(id);

function h(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

// 1234567 -> "1,2 MB"; 340000 -> "332 KB"
function fmtSize(bytes) {
  if (bytes >= 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1).replace(".", ",") + " MB";
  return Math.max(1, Math.round(bytes / 1024)) + " KB";
}
function fmtDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
}

function flash(text, ok = true) {
  const m = $("msg");
  m.textContent = text;
  m.className = ok ? "ok" : "bad";
  m.style.display = "block";
  clearTimeout(flash.t);
  flash.t = setTimeout(() => { m.style.display = "none"; }, 4000);
}
const showError = e => flash(e.errors ? e.errors.join(" · ") : "Có lỗi xảy ra", false);

async function loadList() {
  const items = await api("GET", BASE);
  const rows = $("rows");
  rows.replaceChildren();
  items.forEach(item => rows.append(row(item)));
  $("empty").hidden = items.length > 0;
  $("list").hidden = items.length === 0;
}

function row(item) {
  const tr = h("tr");
  const kind = item.kind === "pdf" ? "PDF" : "Word";
  const actions = h("td");
  const download = h("a", "Tải về", "btn");
  download.href = `${BASE}/${item.id}/download`;
  const edit = h("button", "Sửa");
  edit.type = "button";
  edit.onclick = () => editRow(tr, item);
  const del = h("button", "Xoá", "danger");
  del.type = "button";
  del.onclick = () => remove(item);
  actions.append(download, " ", edit, " ", del);
  tr.append(h("td", item.name), h("td", item.note || "—"), h("td", kind), h("td", fmtSize(item.size)),
            h("td", fmtDate(item.uploaded_at)), actions);
  return tr;
}

// Đổi tên/ghi chú ngay trên dòng
function editRow(tr, item) {
  const name = h("input"), note = h("input");
  name.value = item.name; note.value = item.note;
  const save = h("button", "Lưu", "main"), cancel = h("button", "Huỷ");
  save.type = cancel.type = "button";
  save.onclick = async () => {
    try {
      await api("PUT", `${BASE}/${item.id}`, { name: name.value, note: note.value });
      await loadList();
      flash("Đã lưu");
    } catch (e) { showError(e); }
  };
  cancel.onclick = () => loadList().catch(showError);
  const tds = tr.children;
  tds[0].replaceChildren(name);
  tds[1].replaceChildren(note);
  tds[5].replaceChildren(save, " ", cancel);
}

async function remove(item) {
  if (!confirm(`Xoá CV "${item.name}"? Các job đang dùng CV này sẽ về "chưa chọn". Không hoàn tác được.`)) return;
  try {
    await api("DELETE", `${BASE}/${item.id}`);
    await loadList();
    flash("Đã xoá");
  } catch (e) { showError(e); }
}

$("upload").onclick = async () => {
  const file = $("u-file").files[0];
  if (!file) return flash("Chưa chọn file", false);
  const fd = new FormData();
  fd.append("file", file);
  fd.append("name", $("u-name").value);
  fd.append("note", $("u-note").value);
  try {
    await api("POST", BASE, fd);
    $("u-file").value = $("u-name").value = $("u-note").value = "";
    await loadList();
    flash("Đã tải lên");
  } catch (e) { showError(e); }
};
$("logout").onclick = async () => { await api("POST", "/api/logout"); location.href = "/login.html"; };
loadList().catch(showError);
