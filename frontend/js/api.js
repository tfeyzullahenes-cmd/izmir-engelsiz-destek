// API istemcisi ve oturum durumu
const TOKEN_KEY = "ed_token";
const USER_KEY = "ed_user";
const WARD_KEY = "ed_ward";

function safeGet(store, key) { try { return store.getItem(key); } catch { return null; } }
function safeSet(store, key, val) { try { val == null ? store.removeItem(key) : store.setItem(key, val); } catch { /* yok say */ } }

export const session = {
  get token() { return safeGet(sessionStorage, TOKEN_KEY); },
  get user() { try { return JSON.parse(safeGet(sessionStorage, USER_KEY) || "null"); } catch { return null; } },
  set(token, user) { safeSet(sessionStorage, TOKEN_KEY, token); safeSet(sessionStorage, USER_KEY, JSON.stringify(user)); },
  setUser(user) { safeSet(sessionStorage, USER_KEY, JSON.stringify(user)); },
  clear() { [TOKEN_KEY, USER_KEY, WARD_KEY].forEach((k) => safeSet(sessionStorage, k, null)); },
  // Vasi hangi vatandaş adına işlem yapıyor
  get ward() { try { return JSON.parse(safeGet(sessionStorage, WARD_KEY) || "null"); } catch { return null; } },
  set ward(w) { safeSet(sessionStorage, WARD_KEY, w ? JSON.stringify(w) : null); },
};

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export async function api(path, { method = "GET", body, query, form } = {}) {
  const url = new URL(path, location.origin);
  if (query) {
    Object.entries(query).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v); });
  }
  const headers = {};
  if (session.token) headers.Authorization = `Bearer ${session.token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }

  let res;
  try {
    res = await fetch(url, { method, headers, body: payload });
  } catch {
    throw new ApiError(0, "Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.");
  }
  if (res.status === 401 && session.token) {
    session.clear();
    location.hash = "#/giris";
    throw new ApiError(401, "Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.");
  }
  const isJson = (res.headers.get("content-type") || "").includes("application/json");
  const data = isJson ? await res.json() : null;
  if (!res.ok) {
    let msg = data && data.detail;
    if (Array.isArray(msg)) msg = msg.map((e) => e.msg).join(" • ");
    throw new ApiError(res.status, msg || `İşlem başarısız (${res.status}).`);
  }
  return data;
}

// Vatandaş uç noktaları: vasi için citizen_id otomatik eklenir
export function citizenApi(path, opts = {}) {
  const u = session.user;
  if (u && u.role === "guardian" && session.ward) {
    opts.query = { ...(opts.query || {}), citizen_id: session.ward.citizen_id };
  }
  return api(`/api/citizen${path}`, opts);
}

export async function downloadDocument(id, name) {
  const res = await fetch(`/api/documents/${id}`, { headers: { Authorization: `Bearer ${session.token}` } });
  if (!res.ok) throw new ApiError(res.status, "Belge indirilemedi.");
  const blob = await res.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name || "belge";
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
