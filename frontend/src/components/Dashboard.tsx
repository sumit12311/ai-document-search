import React, { useEffect, useState, useRef } from "react";
import { api, DocumentResponse, UserResponse } from "../services/api";

interface DashboardProps {
  onDocumentSelect: (docId: number) => void;
  onSignOut: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onDocumentSelect, onSignOut }) => {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [currentUser, setCurrentUser] = useState<UserResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsLoading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Fetch initial profile & documents
  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        const user = await api.getMe();
        setCurrentUser(user);
        
        const docs = await api.listDocuments();
        setDocuments(docs);
      } catch (err: any) {
        setError("Failed to retrieve profile or workspace data.");
      }
    };
    fetchInitialData();
  }, []);

  // Poll processing documents every 3 seconds until completed/failed
  useEffect(() => {
    const hasUnfinishedDocs = documents.some(
      (d) => d.status === "PENDING" || d.status === "PROCESSING"
    );
    if (!hasUnfinishedDocs) return;

    const interval = setInterval(async () => {
      try {
        const docs = await api.listDocuments();
        setDocuments(docs);
      } catch (err) {
        console.error("Status polling failed:", err);
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [documents]);

  const handleFileUpload = async (file: File) => {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Invalid file format. Only PDF files are supported.");
      return;
    }

    setError(null);
    setIsLoading(true);

    try {
      const newDoc = await api.uploadDocument(file);
      setDocuments((prev) => [newDoc, ...prev]);
    } catch (err: any) {
      setError(err.message || "Failed to upload document. Ensure you have Editor or Admin access.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleDelete = async (e: React.MouseEvent, docId: number) => {
    e.stopPropagation(); // Avoid triggering document selection
    if (!window.confirm("Are you sure you want to permanently delete this document?")) return;

    try {
      await api.deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
    } catch (err: any) {
      setError("Failed to delete document. Ensure you are the owner or an administrator.");
    }
  };

  return (
    <div className="dashboard-layout">
      {/* Workspace Sidebar */}
      <aside className="sidebar">
        <div className="logo-section">
          <span className="logo-icon">🔍</span>
          <span className="logo-text">DocIntel AI</span>
        </div>

        <nav className="sidebar-menu">
          <div className="menu-item active">
            <span>📂</span>
            <span>All Documents</span>
          </div>
        </nav>

        {currentUser && (
          <div className="profile-section">
            <div className="profile-info">
              <span className="profile-name">{currentUser.username}</span>
              <span className="profile-email">{currentUser.email}</span>
              <span className="profile-role">{currentUser.role}</span>
            </div>
            <button className="btn-secondary btn-signout" onClick={onSignOut}>
              Sign Out
            </button>
          </div>
        )}
      </aside>

      {/* Main Workspace Area */}
      <main className="main-content">
        <div className="section-header">
          <div>
            <h1 className="section-title">Knowledge Workspace</h1>
            <p className="section-subtitle">
              Upload PDF files to start indexing and executing conversational semantic RAG checks.
            </p>
          </div>
        </div>

        {error && <div className="error-alert">{error}</div>}

        {/* Drag & Drop File Zone */}
        <div
          className="upload-dropzone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            type="file"
            ref={fileInputRef}
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                handleFileUpload(e.target.files[0]);
              }
            }}
            style={{ display: "none" }}
            accept=".pdf"
          />
          <span className="upload-icon">📥</span>
          <span className="upload-title">
            {isUploading ? "Uploading & Initializing Task Queue..." : "Drag and Drop PDF files here, or Click to Browse"}
          </span>
          <span className="upload-subtitle">Maximum PDF size: 10MB</span>
        </div>

        {/* Grid of Documents */}
        <div className="document-grid">
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="doc-card"
              onClick={() => doc.status === "COMPLETED" && onDocumentSelect(doc.id)}
            >
              <div className="doc-meta">
                <span className="doc-icon">📄</span>
                <button
                  className="btn-danger btn-delete"
                  onClick={(e) => handleDelete(e, doc.id)}
                  title="Delete document"
                >
                  🗑️
                </button>
              </div>

              <div className="doc-name">{doc.filename}</div>

              <div className="doc-status-row">
                <span className="doc-date">
                  {new Date(doc.created_at).toLocaleDateString()}
                </span>
                <span className={`status-badge status-${doc.status.toLowerCase()}`}>
                  <span className="badge-dot" />
                  {doc.status}
                </span>
              </div>
            </div>
          ))}
          {documents.length === 0 && (
            <div className="doc-card" style={{ cursor: "default", gridColumn: "1 / -1", textAlign: "center", padding: "40px" }}>
              <div style={{ fontSize: "24px" }}>📭</div>
              <div style={{ color: "var(--text-secondary)", marginTop: "10px" }}>No documents uploaded yet.</div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};
