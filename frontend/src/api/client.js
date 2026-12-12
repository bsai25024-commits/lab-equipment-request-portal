/**
 * Plain fetch wrapper using relative /api/v1/... URLs.
 * No secrets, tokens, or crypto live in the browser —
 * authentication relies on the HttpOnly cookie set by FastAPI.
 */
export async function apiRequest(path, options = {}) {
  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(path, {
    ...options,
    headers,
    credentials: "same-origin",
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = {
      success: false,
      message: `Unexpected non-JSON response (HTTP ${response.status})`,
      data: null,
      errors: null,
    };
  }

  if (!response.ok || !payload?.success) {
    let detail = payload?.message || `Request failed (${response.status})`;
    if (Array.isArray(payload?.errors) && payload.errors.length > 0) {
      const fieldMsgs = payload.errors
        .map((e) => `${e.field.replace(/^body\./, "")}: ${e.message}`)
        .join("; ");
      detail = `${detail} — ${fieldMsgs}`;
    }
    const err = new Error(detail);
    err.status = response.status;
    err.payload = payload;
    throw err;
  }

  return payload;
}
