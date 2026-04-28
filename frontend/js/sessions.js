import { listSessions, getSession } from "./api.js";
import { renderChatMessages } from "./chat.js";

let sessions = [];
let currentSessionId = null;
const pendingSessions = new Map(); // sid -> { created_at: Date }

export function getCurrentSessionId() {
  return currentSessionId;
}

export function setCurrentSessionId(sid) {
  currentSessionId = sid;
}

export function confirmSession(sid) {
  pendingSessions.delete(sid);
}

function uuid() {
  return crypto.randomUUID
    ? crypto.randomUUID()
    : Date.now().toString(36) + Math.random().toString(36).slice(2);
}

function formatTime(isoStr) {
  const d = new Date(isoStr);
  const now = new Date();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  const time = `${hh}:${mi}`;
  if (d.getFullYear() !== now.getFullYear()) return `${d.getFullYear()}-${mm}-${dd} ${time}`;
  if (d.getDate() !== now.getDate() || d.getMonth() !== now.getMonth()) return `${mm}-${dd} ${time}`;
  return time;
}

export async function loadSessions() {
  try {
    sessions = await listSessions();
    render();
  } catch (e) {
    console.error("loadSessions", e);
  }
}

export function render() {
  const el = document.getElementById("sessionList");
  const items = [];

  for (const s of sessions) {
    items.push({
      id: s.session_id,
      title: s.title || s.session_id.slice(0, 12),
      created_at: s.created_at,
      is_pending: false,
    });
  }

  for (const [sid, meta] of pendingSessions) {
    items.push({
      id: sid,
      title: "新对话",
      created_at: meta.created_at.toISOString(),
      is_pending: true,
    });
  }

  items.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

  el.innerHTML = items
    .map(
      (item) =>
        `<div class="session-item${item.id === currentSessionId ? " active" : ""}" onclick="window.__switchSession('${item.id}')">
          <div class="session-title">${item.title}</div>
          <div class="session-time">${formatTime(item.created_at)}</div>
        </div>`
    )
    .join("");
}

export function newSession() {
  const sid = uuid();
  pendingSessions.set(sid, { created_at: new Date() });
  currentSessionId = sid;
  document.getElementById("chatArea").innerHTML = "";
  render();
}

export async function switchSession(sid) {
  if (sid === currentSessionId) return;

  if (pendingSessions.has(sid)) {
    currentSessionId = sid;
    document.getElementById("chatArea").innerHTML = "";
    render();
    return;
  }

  try {
    const data = await getSession(sid);
    currentSessionId = sid;
    renderChatMessages(data.messages || []);
    render();
  } catch (e) {
    console.error(e);
  }
}

window.__switchSession = switchSession;
window.__newSession = newSession;
