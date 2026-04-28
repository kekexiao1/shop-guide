import { streamChat } from "./api.js";
import { getCurrentSessionId, setCurrentSessionId, confirmSession, loadSessions, render } from "./sessions.js";

function escapeHtml(text) {
  const d = document.createElement("div");
  d.textContent = text;
  return d.innerHTML;
}

function renderAssistant(text) {
  return marked.parse(text, { breaks: true });
}

export function renderChatMessages(msgs) {
  const el = document.getElementById("chatArea");
  el.innerHTML = msgs
    .map((m) => {
      const avatar = m.role === "user" ? "😊" : "🤖";
      const content = m.role === "assistant" ? renderAssistant(m.content) : escapeHtml(m.content);
      return `<div class="msg ${m.role}"><div class="avatar">${avatar}</div><div class="bubble">${content}</div></div>`;
    })
    .join("");
  el.scrollTop = el.scrollHeight;
}

function appendMessage(role, content, isStreaming) {
  const el = document.getElementById("chatArea");
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  const avatar = role === "user" ? "😊" : "🤖";
  const bubbleContent = role === "assistant" ? renderAssistant(content) : escapeHtml(content);
  div.innerHTML = `<div class="avatar">${avatar}</div><div class="bubble">${bubbleContent}</div>`;
  if (isStreaming) div.querySelector(".bubble").classList.add("streaming-cursor");
  el.appendChild(div);
  el.scrollTop = el.scrollHeight;
  return { bubble: div.querySelector(".bubble"), div };
}

export async function send() {
  const input = document.getElementById("queryInput");
  const query = input.value.trim();
  if (!query) return;
  input.value = "";

  const sendBtn = document.getElementById("sendBtn");
  sendBtn.disabled = true;

  appendMessage("user", query);

  const { bubble } = appendMessage("assistant", '<span class="typing-dots">正在检索</span>', true);
  const full = { text: "" };
  let firstToken = true;

  let sid = getCurrentSessionId();

  try {
    const reader = await streamChat(query, sid);
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed.startsWith("data: ")) continue;
        try {
          const data = JSON.parse(trimmed.slice(6));
          if (data.type === "session_id") {
            sid = data.content;
            setCurrentSessionId(sid);
            confirmSession(sid);
            render();
          } else if (data.type === "t") {
            full.text += data.content;
            bubble.innerHTML = renderAssistant(full.text);
            bubble.classList.add("streaming-cursor");
            document.getElementById("chatArea").scrollTop =
              document.getElementById("chatArea").scrollHeight;
          } else if (data.type === "done") {
            bubble.classList.remove("streaming-cursor");
            bubble.innerHTML = renderAssistant(full.text);
          }
        } catch (e) {}
      }
    }
  } catch (e) {
    bubble.textContent = "请求出错: " + e.message;
    bubble.parentElement.className = "msg error";
  }

  bubble.classList.remove("streaming-cursor");
  sendBtn.disabled = false;
  loadSessions();
}

window.__send = send;
