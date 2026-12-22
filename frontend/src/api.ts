export type User = { id: number; email: string; full_name: string; role: string };
export type TokenPair = { access_token: string; refresh_token: string; token_type: string };

const API = '';

function getToken() {
  return localStorage.getItem('access_token') || '';
}
export function setTokens(tokens: TokenPair) {
  localStorage.setItem('access_token', tokens.access_token);
  localStorage.setItem('refresh_token', tokens.refresh_token);
}
export function clearTokens() {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
}

async function request(path: string, options: RequestInit = {}) {
  const headers: Record<string, string> = { 'Content-Type': 'application/json', ...(options.headers as any || {}) };
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const res = await fetch(`${API}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try { const b = await res.json(); msg = b.detail || b.message || JSON.stringify(b); } catch {}
    throw new Error(msg);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  register: (data: { email: string; password: string; full_name: string }) => request('/v1/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: (data: { email: string; password: string }) => request('/v1/auth/login-json', { method: 'POST', body: JSON.stringify(data) }),
  me: () => request('/v1/auth/me'),
  searchStocks: (q: string) => request(`/v1/stocks/search?q=${encodeURIComponent(q)}`),
  getStock: (symbol: string) => request(`/v1/stocks/${encodeURIComponent(symbol)}`),
  getHistory: (symbol: string) => request(`/v1/stocks/${encodeURIComponent(symbol)}/history`),
  predict: (symbol: string, horizon_minutes = 60) => request('/v1/predictions/predict', { method: 'POST', body: JSON.stringify({ symbol, horizon_minutes }) }),
  predictions: () => request('/v1/predictions'),
  marketTrends: () => request('/v1/market-trends'),
  portfolio: () => request('/v1/portfolio'),
  addPortfolio: (data: { symbol: string; quantity: number; avg_buy_price: number }) => request('/v1/portfolio', { method: 'POST', body: JSON.stringify(data) }),
  deletePortfolio: (id: number) => request(`/v1/portfolio/${id}`, { method: 'DELETE' }),
};
