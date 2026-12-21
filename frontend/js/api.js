// Gọi API backend. Chưa đăng nhập (401) thì chuyển về trang đăng nhập.
// Lỗi trả về là Error có .status và .errors (danh sách thông báo tiếng Việt).
async function api(method, path, body) {
  const opt = { method, credentials: "same-origin", headers: {} };
  if (body instanceof FormData) {
    opt.body = body;
  } else if (body !== undefined || method === "POST" || method === "PUT") {
    opt.headers["Content-Type"] = "application/json";
    opt.body = JSON.stringify(body === undefined ? {} : body);
  }
  const res = await fetch(path, opt);
  if (res.status === 401 && path !== "/api/login") {
    location.href = "/login.html";
    throw new Error("unauthorized");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error("api");
    err.status = res.status;
    err.errors = data.errors || [data.error || "Có lỗi xảy ra"];
    throw err;
  }
  return data;
}
