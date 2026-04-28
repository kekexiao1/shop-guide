const API_BASE = "http://localhost:8000";

export async function api(url, opts = {}) {
  const resp = await fetch(API_BASE + url, {
    ...opts,
    headers: { "Content-Type": "application/json", ...opts.headers },
  });
  if (!resp.ok) throw new Error(await resp.text());
  return resp;
}

export async function listSessions(limit = 20, offset = 0) {
  return await (await api(`/api/sessions?limit=${limit}&offset=${offset}`)).json();
}

export async function getSession(sid) {
  return await (await api(`/api/sessions/${sid}`)).json();
}

export async function deleteSession(sid) {
  await api(`/api/sessions/${sid}`, { method: "DELETE" });
}

export async function streamChat(query, sessionId) {
  const resp = await fetch(API_BASE + "/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, session_id: sessionId }),
  });
  if (!resp.ok) throw new Error(await resp.text());
  return resp.body.getReader();
}
