import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const THREAD_KEY = "careerbuddy_thread_id";

const UNREACHABLE = "Can't reach the CareerBuddy server. Make sure the backend is running and try again.";

async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new Error(UNREACHABLE);
  }
  if (!res.ok) {
    let detail = `Server error (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }
  return res.json();
}

const SUGGESTIONS = [
  "I'm a backend developer. Which AI career path suits me?",
  "What do I need to become an ML engineer?",
  "I know Python and SQL. Where should I start?",
];

export default function App() {
  const [threadId, setThreadId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [thinking, setThinking] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState("");
  const started = useRef(false);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  async function startNewChat() {
    setError("");
    try {
      const { thread_id } = await api("/new-chat", { method: "POST" });
      localStorage.setItem(THREAD_KEY, thread_id);
      setThreadId(thread_id);
      setMessages([]);
      setInput("");
      inputRef.current?.focus();
    } catch (e) {
      setError(e.message);
    }
  }

  async function loadConversation() {
    setLoadingHistory(true);
    setError("");
    const saved = localStorage.getItem(THREAD_KEY);
    try {
      if (saved) {
        const history = await api(`/history/${encodeURIComponent(saved)}`);
        setThreadId(saved);
        setMessages(history);
      } else {
        await startNewChat();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoadingHistory(false);
    }
  }

  // On first load: resume the saved conversation, or start a new one.
  useEffect(() => {
    if (started.current) return; // guard against StrictMode's double run
    started.current = true;
    loadConversation();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, thinking]);

  async function send(text) {
    const message = (text ?? input).trim();
    if (!message || thinking) return;

    let id = threadId;
    if (!id) {
      // backend was down at startup; try again now
      try {
        id = (await api("/new-chat", { method: "POST" })).thread_id;
        localStorage.setItem(THREAD_KEY, id);
        setThreadId(id);
      } catch (e) {
        setError(e.message);
        return;
      }
    }

    setError("");
    setInput("");
    setMessages((m) => [...m, { role: "user", content: message }]);
    setThinking(true);
    try {
      const { reply } = await api("/chat", {
        method: "POST",
        body: JSON.stringify({ thread_id: id, message }),
      });
      setMessages((m) => [...m, { role: "assistant", content: reply }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setThinking(false);
      inputRef.current?.focus();
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  const empty = !loadingHistory && messages.length === 0;

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <span className="logo" aria-hidden="true">CB</span>
          <div>
            <h1>CareerBuddy</h1>
            <p>Your career coach for Data Science, AI and ML</p>
          </div>
        </div>
        <button className="new-chat" onClick={startNewChat} disabled={thinking}>
          + New chat
        </button>
      </header>

      <main className="messages" aria-live="polite">
        {loadingHistory && <p className="status">Loading your conversation…</p>}

        {empty && (
          <div className="welcome">
            <h2>Hi! I'm CareerBuddy.</h2>
            <p>
              Tell me about your background and what you enjoy, and I'll help you pick a path —
              Data Scientist, ML Engineer, AI Engineer or MLOps Engineer — and plan your next steps.
            </p>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => send(s)} disabled={thinking}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="bubble">
              {m.role === "assistant" ? <ReactMarkdown>{m.content}</ReactMarkdown> : m.content}
            </div>
          </div>
        ))}

        {thinking && (
          <div className="msg assistant">
            <div className="bubble thinking">
              Thinking<span className="dots"><span>.</span><span>.</span><span>.</span></span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </main>

      {error && (
        <div className="error" role="alert">
          <span>{error}</span>
          {!threadId && !loadingHistory ? (
            <button onClick={loadConversation}>Retry</button>
          ) : (
            <button onClick={() => setError("")} aria-label="Dismiss">×</button>
          )}
        </div>
      )}

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <textarea
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask about a career path, or tell me about your background…"
          rows={1}
          disabled={loadingHistory}
          autoFocus
        />
        <button type="submit" disabled={thinking || loadingHistory || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
