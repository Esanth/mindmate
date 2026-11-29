export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

let onAuthProblem = () => {};
export const setAuthHandler = (fn) => (onAuthProblem = fn);

export async function api(path, { method = "GET", body } = {}) {
  const opts = { method, headers: { Accept: "application/json" }, credentials: "same-origin" };
  if (method !== "GET") {
    opts.headers["X-MindMate"] = "1";
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body ?? {});
  }
  let res;
  try {
    res = await fetch(path, opts);
  } catch {
    throw new ApiError(0, "network", "Can't reach MindMate right now. Please check your connection.");
  }
  let data = {};
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) {
    const e = new ApiError(res.status, data.error || "error", data.message || "Something went wrong.");
    if (res.status === 401 || data.error === "consent_required") onAuthProblem(e);
    throw e;
  }
  return data;
}
