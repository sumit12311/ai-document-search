// API Communication Service for RAG AI Document Search Platform

export const BASE_URL = 'http://localhost:8000/api/v1';

export type UserRole = 'ADMIN' | 'EDITOR' | 'VIEWER';

export interface UserResponse {
  id: number;
  email: string;
  username: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export type DocumentStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface DocumentResponse {
  id: number;
  filename: string;
  status: DocumentStatus;
  user_id: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentChunkResponse {
  id: number;
  document_id: number;
  content: string;
  page_number: number;
  chunk_index: number;
  vector_id: string;
}

export interface DocumentDetailResponse extends DocumentResponse {
  chunks: DocumentChunkResponse[];
}

export interface ChatMessageResponse {
  id: number;
  session_id: number;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

export interface ChatSessionResponse {
  id: number;
  user_id: number;
  document_id: number;
  created_at: string;
  updated_at: string;
  messages: ChatMessageResponse[];
}

export interface ReferencedChunk {
  page_number: number;
  chunk_index: number;
  content: string;
  search_score: number;
}

export interface RAGChatResponse {
  answer: string;
  session_id: number;
  referenced_chunks: ReferencedChunk[];
}

class ApiService {
  private tokenKey = 'rag_search_token';

  // Saves JWT token to localStorage
  setToken(token: string): void {
    localStorage.setItem(this.tokenKey, token);
  }

  // Retrieves JWT token from localStorage
  getToken(): string | null {
    return localStorage.getItem(this.tokenKey);
  }

  // Clears JWT token from localStorage
  clearToken(): void {
    localStorage.removeItem(this.tokenKey);
  }

  // Secure request utility that appends token automatically
  private async request<T>(endpoint: string, options: RequestInit = {}, requiresAuth = true): Promise<T> {
    const url = `${BASE_URL}${endpoint}`;
    
    const headers = new Headers(options.headers || {});
    
    // Automatically append Authorization: Bearer <token>
    if (requiresAuth) {
      const token = this.getToken();
      if (token) {
        headers.set('Authorization', `Bearer ${token}`);
      }
    }

    // Automatically set Content-Type if body is not FormData
    if (options.body && !(options.body instanceof FormData)) {
      if (!headers.has('Content-Type')) {
        headers.set('Content-Type', 'application/json');
      }
    }

    const config: RequestInit = {
      ...options,
      headers,
    };

    try {
      const response = await fetch(url, config);

      if (response.status === 401) {
        this.clearToken();
        // Option to reload or redirect can be handled at App level
      }

      if (!response.ok) {
        let errorMessage = 'An error occurred';
        try {
          const errData = await response.json();
          errorMessage = errData.detail || errData.message || errorMessage;
        } catch {
          errorMessage = await response.text() || errorMessage;
        }
        throw new Error(errorMessage);
      }

      if (response.status === 204) {
        return {} as T;
      }

      return await response.json() as T;
    } catch (error) {
      console.error(`API Error on [${options.method || 'GET'}] ${endpoint}:`, error);
      throw error;
    }
  }

  // Register a new user
  async register(email: string, username: string, password: string): Promise<UserResponse> {
    return this.request<UserResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, username, password }),
    }, false);
  }

  // Login via Standard OAuth2 form urlencoded payload
  async login(username: string, password: string): Promise<TokenResponse> {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);

    return this.request<TokenResponse>('/auth/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: params.toString(),
    }, false);
  }

  // Login via Secure application JSON payload as fallback/alternative
  async loginJson(usernameOrEmail: string, password: string): Promise<TokenResponse> {
    return this.request<TokenResponse>('/auth/login/json', {
      method: 'POST',
      body: JSON.stringify({ username_or_email: usernameOrEmail, password }),
    }, false);
  }

  // Get current authenticated user details
  async getMe(): Promise<UserResponse> {
    return this.request<UserResponse>('/auth/me', {
      method: 'GET',
    });
  }

  // Upload a PDF document
  async uploadDocument(file: File): Promise<DocumentResponse> {
    const formData = new FormData();
    formData.append('file', file);

    return this.request<DocumentResponse>('/documents/upload', {
      method: 'POST',
      body: formData,
    });
  }

  // List all uploaded documents
  async listDocuments(): Promise<DocumentResponse[]> {
    return this.request<DocumentResponse[]>('/documents/', {
      method: 'GET',
    });
  }

  // Get details of a specific document with text chunks
  async getDocumentDetails(docId: number): Promise<DocumentDetailResponse> {
    return this.request<DocumentDetailResponse>(`/documents/${docId}`, {
      method: 'GET',
    });
  }

  // Delete a document, chunks and vectors
  async deleteDocument(docId: number): Promise<void> {
    return this.request<void>(`/documents/${docId}`, {
      method: 'DELETE',
    });
  }

  // Conversational RAG Chat
  async ragChat(docId: number, prompt: string, sessionId?: number | null): Promise<RAGChatResponse> {
    return this.request<RAGChatResponse>(`/documents/${docId}/chat`, {
      method: 'POST',
      body: JSON.stringify({
        prompt,
        session_id: sessionId || null,
      }),
    });
  }

  // List past chat sessions for a specific document
  async listSessions(docId: number): Promise<ChatSessionResponse[]> {
    return this.request<ChatSessionResponse[]>(`/documents/${docId}/sessions`, {
      method: 'GET',
    });
  }

  // Retrieve details and chat history of a session
  async getSessionDetails(sessionId: number): Promise<ChatSessionResponse> {
    return this.request<ChatSessionResponse>(`/documents/sessions/${sessionId}`, {
      method: 'GET',
    });
  }
}

export const api = new ApiService();
export default api;
