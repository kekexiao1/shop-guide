import { listSessions, getSession, deleteSession } from "./api.js";
import { renderChatMessages } from "./chat.js";

const PAGE_SIZE = 20;
let sessions = [];
let totalSessions = 0;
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
    const data = await listSessions(PAGE_SIZE, 0);
    sessions = data.sessions || [];
    totalSessions = data.total || 0;
    render();
  } catch (e) {
    console.error("loadSessions", e);
  }
}

export async function loadMoreSessions() {
  const hasMore = sessions.length < totalSessions;
  if (!hasMore) return;
  try {
    const data = await listSessions(PAGE_SIZE, sessions.length);
    const newList = data.sessions || [];
    sessions = sessions.concat(newList);
    totalSessions = data.total || totalSessions;
    render();
  } catch (e) {
    console.error("loadMoreSessions", e);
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

  const listHtml = items
    .map(
      (item) =>
        `<div class="session-item${item.id === currentSessionId ? " active" : ""}" onclick="window.__switchSession('${item.id}')">
          <div class="session-title">${item.title}</div>
          <div class="session-time">
            ${formatTime(item.created_at)}
            ${item.is_pending ? "" : `<span class="session-del" onclick="event.stopPropagation();window.__deleteSession('${item.id}')">✕</span>`}
          </div>
        </div>`
    )
    .join("");

  const hasMore = sessions.length < totalSessions;
  const moreBtn = hasMore
    ? `<div class="session-more" onclick="window.__loadMore()">加载更多 (${sessions.length}/${totalSessions})</div>`
    : (totalSessions > 0
        ? `<div class="session-more-end">已加载全部 ${totalSessions} 条</div>`
        : "");

  el.innerHTML = listHtml + moreBtn;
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

  const chatArea = document.getElementById("chatArea");
  chatArea.innerHTML = '<div class="session-loading fade-in">加载历史消息...</div>';
  render();

  try {
    const data = await getSession(sid);
    currentSessionId = sid;
    renderChatMessages(data.messages || []);
    render();
  } catch (e) {
    console.error(e);
    chatArea.innerHTML = '<div class="error fade-in">加载失败，请重试</div>';
  }
}

export async function removeSession(sid) {
  try {
    await deleteSession(sid);
  } catch (e) {
    console.error(e);
  }
  if (sid === currentSessionId) {
    currentSessionId = null;
    document.getElementById("chatArea").innerHTML = "";
  }
  loadSessions();
}

window.__switchSession = switchSession;
window.__newSession = newSession;
window.__deleteSession = removeSession;
window.__loadMore = loadMoreSessions;
