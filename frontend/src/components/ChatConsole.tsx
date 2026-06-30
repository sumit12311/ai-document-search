import React, { useEffect, useState, useRef } from "react";
import {
  api,
  ChatSessionResponse,
  DocumentDetailResponse,
  ReferencedChunk,
} from "../services/api";

interface ChatConsoleProps {
  docId: number;
  onBack: () => void;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  referenced_chunks?: ReferencedChunk[];
}

export const ChatConsole: React.FC<ChatConsoleProps> = ({ docId, onBack }) => {
  const [docDetails, setDocDetails] = useState<DocumentDetailResponse | null>(null);
  const [sessions, setSessions] = useState<ChatSessionResponse[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [activeModalExcerpt, setActiveModalExcerpt] = useState<ReferencedChunk | null>(null);
  
  const chatStreamEndRef = useRef<HTMLDivElement>(null);

  // Load document info and sessions
  useEffect(() => {
    const loadDetails = async () => {
      try {
        const details = await api.getDocumentDetails(docId);
        setDocDetails(details);

        const activeSessions = await api.listSessions(docId);
        setSessions(activeSessions);
      } catch (err: any) {
        setError("Failed to load document conversation workspace.");
      }
    };
    loadDetails();
  }, [docId]);

  // Smooth auto-scroll chat stream to bottom when messages update
  useEffect(() => {
    chatStreamEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const loadSession = async (sessionId: number) => {
    setError(null);
    setActiveSessionId(sessionId);
    try {
      const session = await api.getSessionDetails(sessionId);
      const formattedMessages: Message[] = session.messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));
      setMessages(formattedMessages);
    } catch (err) {
      setError("Failed to load chat history for this session.");
    }
  };

  const handleStartNewSession = () => {
    setActiveSessionId(null);
    setMessages([]);
    setError(null);
  };

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || isLoading) return;

    const userPrompt = prompt.trim();
    setPrompt("");
    setError(null);
    setIsLoading(true);

    // Append user query first for smooth instant UI response
    setMessages((prev) => [...prev, { role: "user", content: userPrompt }]);

    try {
      const data = await api.ragChat(docId, userPrompt, activeSessionId);
      
      // Save assistant response
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
          referenced_chunks: data.referenced_chunks,
        },
      ]);

      // If a new session was created, refresh list and activate it
      if (!activeSessionId) {
        setActiveSessionId(data.session_id);
        const activeSessions = await api.listSessions(docId);
        setSessions(activeSessions);
      }
    } catch (err: any) {
      setError("RAG generation failed. Please ensure the backend and vector DB services are fully connected.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-workspace">
      {/* Sessions Left Pane */}
      <aside className="chat-sidebar">
        <div className="chat-sidebar-header">
          <button className="btn-back" onClick={onBack}>
            ◀ Back to Workspace
          </button>
          {docDetails && (
            <div className="chat-doc-info">
              <span className="chat-doc-name">{docDetails.filename}</span>
              <span className="profile-role">
                Indexed: {docDetails.chunks.length} fragments
              </span>
            </div>
          )}
        </div>

        <div className="sessions-panel">
          <button
            className="btn-primary"
            style={{ width: "100%", marginBottom: "20px", fontSize: "13px" }}
            onClick={handleStartNewSession}
          >
            ＋ New Conversation
          </button>

          <div className="sessions-title">Conversations</div>
          <div className="session-list">
            {sessions.map((s) => (
              <div
                key={s.id}
                className={`session-item ${activeSessionId === s.id ? "active" : ""}`}
                onClick={() => loadSession(s.id)}
              >
                <span>💬 Chat Session #{s.id}</span>
                <span className="session-date">
                  Updated: {new Date(s.updated_at).toLocaleTimeString()}
                </span>
              </div>
            ))}
            {sessions.length === 0 && (
              <div style={{ fontSize: "12px", color: "var(--text-muted)", textAlign: "center", padding: "10px" }}>
                No past sessions.
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Conversational Stream */}
      <main className="chat-main">
        <header className="chat-header">
          <span className="chat-header-title">
            {activeSessionId ? `Session Thread #${activeSessionId}` : "New Session Thread"}
          </span>
        </header>

        {error && <div className="error-alert" style={{ margin: "20px 30px" }}>{error}</div>}

        <div className="chat-stream">
          {messages.map((msg, index) => (
            <div key={index} className={`chat-bubble-row ${msg.role}`}>
              <div className="chat-bubble">
                <div>{msg.content}</div>

                {msg.role === "assistant" && msg.referenced_chunks && msg.referenced_chunks.length > 0 && (
                  <div>
                    <div className="sources-title">Attribution Sources</div>
                    <div className="sources-row">
                      {msg.referenced_chunks.map((hit, hIdx) => (
                        <div
                          key={hIdx}
                          className="source-card"
                          onClick={() => setActiveModalExcerpt(hit)}
                          title="Click to view full text excerpt"
                        >
                          <span>📄 Page {hit.page_number}</span>
                          <span className="source-score">
                            ({(hit.search_score * 100).toFixed(0)}% match)
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}

          {isLoading && (
            <div className="chat-bubble-row assistant">
              <div className="chat-bubble">
                <div className="typing-indicator">
                  <span>Assembling context & synthesizing answer</span>
                  <div className="indicator-dot" />
                  <div className="indicator-dot" />
                  <div className="indicator-dot" />
                </div>
              </div>
            </div>
          )}

          {messages.length === 0 && !isLoading && (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", flex: 1, color: "var(--text-muted)", gap: "10px" }}>
              <span style={{ fontSize: "32px" }}>🤖</span>
              <span>Ask questions about this PDF. GPT-4 will answer based ONLY on document segments.</span>
            </div>
          )}
          <div ref={chatStreamEndRef} />
        </div>

        {/* Chat prompt input area */}
        <div className="chat-input-area">
          <form className="chat-input-form" onSubmit={handleSendChat}>
            <textarea
              className="chat-text-input"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Query document excerpts... e.g. What are the key takeaways?"
              required
              disabled={isLoading}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSendChat(e);
                }
              }}
            />
            <button type="submit" className="btn-primary btn-send" disabled={isLoading}>
              ⚡
            </button>
          </form>
        </div>
      </main>

      {/* Excerpt Details Modal Overlay */}
      {activeModalExcerpt && (
        <div className="source-modal-overlay" onClick={() => setActiveModalExcerpt(null)}>
          <div className="source-modal" onClick={(e) => e.stopPropagation()}>
            <div className="source-modal-header">
              <h2 className="source-modal-title">
                Document Source Excerpt — Page {activeModalExcerpt.page_number}
              </h2>
              <button
                className="btn-danger"
                onClick={() => setActiveModalExcerpt(null)}
                style={{ padding: "4px 8px" }}
              >
                ✕
              </button>
            </div>
            <div className="source-modal-content">
              {activeModalExcerpt.content}
            </div>
            <div style={{ marginTop: "16px", fontSize: "11px", color: "var(--text-muted)", display: "flex", justifyContent: "space-between" }}>
              <span>Chunk Index: #{activeModalExcerpt.chunk_index}</span>
              <span style={{ color: "var(--accent-blue)", fontWeight: "bold" }}>
                Cosine Similarity: {(activeModalExcerpt.search_score * 100).toFixed(2)}%
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
