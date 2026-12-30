// API client: attaches the JWT from localStorage to every request and
// normalises error messages from FastAPI responses.

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const TOKEN_KEY = "resolvehub_token";
const USER_KEY = "resolvehub_user";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY));
  } catch {
    return null;
  }
}

export function storeSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new Error(
      "Could not reach the API. Is the backend running on " + API_URL + "?"
    );
  }

  if (response.status === 204) return null;

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) clearSession();
    const detail = data.detail;
    if (Array.isArray(detail)) {
      // FastAPI validation errors: [{loc, msg}, ...]
      throw new Error(detail.map((d) => d.msg).join(". "));
    }
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (name, email, password) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    }),
  me: () => request("/auth/me"),
  dashboardStats: () => request("/dashboard/stats"),
  listUsers: (role) => request(`/users${role ? `?role=${role}` : ""}`),
  listTickets: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined && value !== false) {
        query.set(key, value);
      }
    });
    return request(`/tickets?${query.toString()}`);
  },
  getTicket: (id) => request(`/tickets/${id}`),
  createTicket: (payload) =>
    request("/tickets", { method: "POST", body: JSON.stringify(payload) }),
  updateTicket: (id, payload) =>
    request(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteTicket: (id) => request(`/tickets/${id}`, { method: "DELETE" }),
  assignTicket: (id, assigneeId) =>
    request(`/tickets/${id}/assign`, {
      method: "POST",
      body: JSON.stringify({ assignee_id: assigneeId }),
    }),
  updateStatus: (id, status) =>
    request(`/tickets/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  listComments: (id) => request(`/tickets/${id}/comments`),
  addComment: (id, body) =>
    request(`/tickets/${id}/comments`, {
      method: "POST",
      body: JSON.stringify({ body }),
    }),
  listActivity: (id) => request(`/tickets/${id}/activity`),
};
