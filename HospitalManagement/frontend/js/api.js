(function () {
  const apiHost = window.location.hostname || "127.0.0.1";
  const apiProtocol = window.location.protocol === "https:" ? "https:" : "http:";
  const defaultApiUrl = `${apiProtocol}//${apiHost}:8000/api`;
  const TOKEN_KEY = "medicare_api_token";
  const BASE_KEY = "medicare_api_base";
  const strip = url => String(url).replace(/\/$/, "");

  // Order: explicit setting -> last base that worked -> same host as this page -> 127.0.0.1 -> localhost.
  // So "page on localhost, Django on 127.0.0.1" (or the reverse) no longer breaks everything.
  const candidates = [];
  const addCandidate = url => { url = strip(url); if (url && !candidates.includes(url)) candidates.push(url); };
  if (window.MEDICARE_API_URL) addCandidate(window.MEDICARE_API_URL);
  try { addCandidate(sessionStorage.getItem(BASE_KEY) || ""); } catch (_) {}
  addCandidate(defaultApiUrl);
  if (!window.MEDICARE_API_URL) { addCandidate("http://127.0.0.1:8000/api"); addCandidate("http://localhost:8000/api"); }
  let BASE_URL = candidates[0];

  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

  class ApiError extends Error {
    constructor(message, status, payload) { super(message); this.status = status; this.payload = payload; }
  }

  // Backend errors look like {success:false, message, errors:{field:[msg]}} (admin API)
  // or {error:"..."} / {field:[msg]} (login API). Turn them into readable text.
  function errorText(payload) {
    if (!payload) return "";
    if (typeof payload === "string") return payload;
    const lines = [];
    const walk = (value, label) => {
      if (value === null || value === undefined) return;
      if (typeof value === "string") { lines.push(label && !["non_field_errors", "detail", "error", "message"].includes(label) ? `${label.replace(/_/g, " ")}: ${value}` : value); return; }
      if (Array.isArray(value)) { value.forEach(v => walk(v, label)); return; }
      if (typeof value === "object") Object.entries(value).forEach(([k, v]) => walk(v, k));
    };
    if (payload.errors) walk(payload.errors);
    if (!lines.length) walk(payload.detail || payload.error || payload.message);
    if (!lines.length && typeof payload === "object") Object.entries(payload).forEach(([k, v]) => { if (!["success", "message"].includes(k)) walk(v, k); });
    return lines.join(" ");
  }

  // Try the current base; on a network failure try the other candidates; GETs also get one short retry
  // (Django's dev server can drop a connection while it reloads).
  async function fetchWithFallback(path, init, isRead) {
    const order = [BASE_URL, ...candidates.filter(base => base !== BASE_URL)];
    let lastError;
    for (let round = 0; round < (isRead ? 2 : 1); round++) {
      for (const base of order) {
        try {
          const response = await fetch(`${base}${path}`, init);
          if (base !== BASE_URL) { BASE_URL = base; window.MediCareAPI && (window.MediCareAPI.baseUrl = base); }
          try { sessionStorage.setItem(BASE_KEY, base); } catch (_) {}
          return response;
        } catch (error) { lastError = error; }
      }
      if (round === 0 && isRead) await sleep(700);
    }
    throw lastError;
  }

  // Tell the person WHICH problem it is. A "no-cors" request can't read the answer, but it only succeeds
  // if something is listening - so: it succeeds => server is up => CORS/host blocking; it fails => server is down.
  async function explainNetworkFailure() {
    const origin = window.location.origin;
    let serverUp = false;
    for (const base of candidates) {
      try { await fetch(`${base}/health/`, { mode: "no-cors", cache: "no-store" }); serverUp = true; break; } catch (_) {}
    }
    if (!serverUp) {
      return `The hospital server is not running (nothing answered at ${candidates.join(" or ")}). ` +
        `Start it by double-clicking start_backend.bat in the backend folder, keep that window open, then reload this page.`;
    }
    return `The hospital server is running, but the browser blocked the request from ${origin} (CORS/host setting). ` +
      `Open this site through http://127.0.0.1:5500 or http://localhost:5500, or add ${origin} to MEDICARE_CORS_ORIGINS in the backend and restart it.`;
  }

  async function request(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    const token = localStorage.getItem(TOKEN_KEY);
    if (token && !options.skipAuth) headers.Authorization = `Token ${token}`;
    const init = { ...options, headers, body: options.body === undefined ? undefined : JSON.stringify(options.body) };
    const isRead = !options.method || options.method === "GET";
    let response;
    try {
      response = await fetchWithFallback(path, init, isRead);
    } catch (_) {
      throw new ApiError(await explainNetworkFailure());
    }
    let payload;
    try { payload = await response.json(); } catch (_) { payload = null; }
    if (!response.ok) {
      if ((response.status === 401 || response.status === 403) && !options.skipAuth) {
        localStorage.removeItem(TOKEN_KEY);
        if (!/\/pages\//.test(location.pathname)) {
          const loginPage = /\/doctor\//.test(location.pathname)
            ? "../pages/doctor-login.html"
            : /\/portal\//.test(location.pathname) ? "../pages/login.html" : "pages/login.html";
          location.href = `${loginPage}?expired=1`;
        }
      }
      throw new ApiError(errorText(payload) || `Request failed (${response.status} ${response.statusText}).`, response.status, payload);
    }
    return payload;
  }

  window.MediCareAPI = {
    baseUrl: BASE_URL,
    health() { return fetchWithFallback("/health/", { cache: "no-store" }, true).then(r => r.ok); },
    tokenKey: TOKEN_KEY,
    request,
    async login(username, password) {
      const result = await request("/auth/login/", { method: "POST", body: { username, password }, skipAuth: true });
      if (!result || !result.token) throw new ApiError("Login succeeded but the server did not return a token.");
      localStorage.setItem(TOKEN_KEY, result.token);
      return result;
    },
    async logout() {
      try { await request("/auth/logout/", { method: "POST" }); }
      finally { localStorage.removeItem(TOKEN_KEY); }
    },
    async currentUser() { return request("/auth/me/"); },
    get(path) { return request(path); },
    post(path, body) { return request(path, { method: "POST", body: body === undefined ? {} : body }); },
    patch(path, body) { return request(path, { method: "PATCH", body }); },
    remove(path) { return request(path, { method: "DELETE" }); },
    isLoggedIn() { return !!localStorage.getItem(TOKEN_KEY); },
    records(result) {
      const data = result && result.data;
      if (Array.isArray(data)) return data;
      if (data && Array.isArray(data.results)) return data.results;
      if (data && typeof data === "object") return [data];
      return [];
    },
    ApiError
  };
}());
