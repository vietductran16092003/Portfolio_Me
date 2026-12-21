// Trang theo dõi ứng tuyển. Mọi dữ liệu đưa vào trang bằng textContent/.value (không innerHTML).
const BASE = "/api/admin/applications";
// Phải khớp với STATUSES trong backend/app/statuses.py
const STATUSES = ["Đã lưu", "Đã nộp", "Đang xét", "Phỏng vấn", "Offer", "Từ chối", "Rút"];
const FIELDS = ["title", "company", "link", "posted_date", "deadline", "applied_date", "notes"];

let cvs = []; // danh sách CV để chọn và hiện tên; rỗng nếu không tải được
let current = null; // job đang mở trong khung chỉnh sửa; null khi đang thêm mới
const $ = id => document.getElementById(id);

function h(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

// "2026-12-31" -> "31/12/2026"; trống -> "—"
function fmtDate(iso) {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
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

function fillSelect(select, options) {
  options.forEach(([value, label]) => { const o = h("option", label); o.value = value; select.append(o); });
}

// ---- kho CV ----
// Tên CV; nếu danh sách CV chưa có id này (không tải được, hoặc CV mới thêm ở tab khác) thì hiện "CV #id" chứ không ẩn đi
const cvName = id => (cvs.find(c => c.id === id) || {}).name || `CV #${id}`;

async function loadCvs() {
  try { cvs = await api("GET", "/api/admin/cv"); }
  catch (e) { cvs = []; flash("Không tải được kho CV: chưa chọn được CV", false); }
  const select = $("f-cv_file_id");
  select.replaceChildren();
  fillSelect(select, [["", "— chưa chọn —"], ...cvs.map(c => [String(c.id), c.name])]);
}

// ---- danh sách ----
async function loadList() {
  const query = new URLSearchParams({ sort: $("sort").value });
  if ($("filter").value) query.set("status", $("filter").value);
  const items = await api("GET", `${BASE}?${query}`);
  const rows = $("rows");
  rows.replaceChildren();
  items.forEach(item => rows.append(row(item)));
  $("empty").hidden = items.length > 0;
  $("list").hidden = items.length === 0;
}

function row(item) {
  const tr = h("tr");
  tr.tabIndex = 0;
  const deadline = h("td", fmtDate(item.deadline));
  if (item.deadline_state === "soon") { deadline.textContent += " ⚠"; deadline.className = "soon"; }
  if (item.deadline_state === "overdue") { deadline.textContent += " — Quá hạn"; deadline.className = "overdue"; }
  tr.append(h("td", item.title), h("td", item.company || "—"), h("td", fmtDate(item.posted_date)),
            deadline, h("td", fmtDate(item.applied_date)), h("td", item.status),
            h("td", (item.cv_file_id && cvName(item.cv_file_id)) || "—"));
  tr.onclick = () => openEditor(item);
  tr.onkeydown = e => { if (e.key === "Enter") openEditor(item); };
  return tr;
}

// ---- khung chỉnh sửa ----
async function openEditor(item) {
  current = item;
  $("editor").hidden = false;
  $("editorTitle").textContent = item ? "Sửa: " + item.title : "Thêm một nơi ứng tuyển";
  FIELDS.forEach(f => { $("f-" + f).value = (item && item[f]) || ""; });
  $("f-status").value = item ? item.status : STATUSES[0];
  const cvSelect = $("f-cv_file_id");
  const cvId = item && item.cv_file_id ? String(item.cv_file_id) : "";
  // CV của job không có trong danh sách chọn: thêm lựa chọn tạm, nếu không Lưu sẽ âm thầm bỏ liên kết CV
  if (cvId && ![...cvSelect.options].some(o => o.value === cvId)) fillSelect(cvSelect, [[cvId, cvName(item.cv_file_id)]]);
  cvSelect.value = cvId;
  $("delete").hidden = !item;
  $("historyBox").hidden = !item;
  const link = $("openLink");
  link.hidden = !(item && /^https?:\/\//i.test(item.link));
  if (!link.hidden) link.href = item.link;
  await loadHistory();
  $("editor").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadHistory() {
  const list = $("history");
  list.replaceChildren();
  if (!current) return;
  const rows = await api("GET", `${BASE}/${current.id}/history`);
  rows.forEach(r => list.append(h("li", `${new Date(r.changed_at).toLocaleString("vi-VN")} — ${r.old_status || "(tạo mới)"} → ${r.new_status}`)));
}

function closeEditor() {
  current = null;
  $("editor").hidden = true;
}

async function save() {
  const body = Object.fromEntries(FIELDS.map(f => [f, $("f-" + f).value]));
  body.cv_file_id = $("f-cv_file_id").value ? Number($("f-cv_file_id").value) : ""; // "" nghĩa là bỏ chọn; backend chỉ nhận số nguyên
  const status = $("f-status").value;
  try {
    let id;
    if (current) {
      id = current.id;
      await api("PUT", `${BASE}/${id}`, body);
      if (status !== current.status) await api("POST", `${BASE}/${id}/status`, { status });
    } else {
      id = (await api("POST", BASE, { ...body, status })).id;
    }
    await loadList();
    const saved = (await api("GET", BASE)).find(x => x.id === id); // danh sách đầy đủ, không bị lọc che mất
    await openEditor(saved);
    flash("Đã lưu");
  } catch (e) { showError(e); }
}

async function remove() {
  if (!current || !confirm("Xoá mục này?")) return;
  try {
    await api("DELETE", `${BASE}/${current.id}`);
    closeEditor();
    await loadList();
    flash("Đã xoá");
  } catch (e) { showError(e); }
}

fillSelect($("filter"), [["", "Tất cả"], ...STATUSES.map(s => [s, s])]);
fillSelect($("f-status"), STATUSES.map(s => [s, s]));
$("filter").onchange = $("sort").onchange = () => loadList().catch(showError);
$("add").onclick = () => openEditor(null);
$("save").onclick = save;
$("delete").onclick = remove;
$("close").onclick = closeEditor;
$("logout").onclick = async () => { await api("POST", "/api/logout"); location.href = "/login.html"; };
loadCvs().then(loadList).catch(showError);
