const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

/**
 * Calls the FastAPI backend compiler endpoint.
 * @param {{ code: string; debug?: boolean; run?: boolean }} params
 * @returns {Promise<{ output: string[] } & Record<string, any>>}
 */
export async function compileRonin({ code, debug = false, run = true }) {
  const res = await fetch(`${API_BASE_URL}/api/compile`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, debug, run }),
  });

  let json;
  try {
    json = await res.json();
  } catch {
    throw new Error(`Backend returned non-JSON response (HTTP ${res.status}).`);
  }

  // FastAPI route returns { success, data } or { success, error }.
  if (!res.ok || json?.success === false) {
    const msg = json?.error || json?.detail || `Compilation failed (HTTP ${res.status}).`;
    throw new Error(msg);
  }

  return json.data;
}

