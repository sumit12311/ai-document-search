# AI Document Search Platform 🔍📄

[![Backend CI Pipeline](https://github.com/sumitsaini/ai-document-search/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/sumitsaini/ai-document-search/actions/workflows/backend-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI Version](https://img.shields.io/badge/fastapi-0.110.0-green.svg)](https://fastapi.tiangolo.com/)

A production-grade, highly scalable **Retrieval-Augmented Generation (RAG)** platform designed for enterprise semantic search and conversational document QA. 

Built using a highly modular **Clean Architecture** on top of **FastAPI** and **React**, with a robust distributed data pipeline powered by **Qdrant** (Vector Database), **PostgreSQL** (metadata), and **Celery & Redis** (asynchronous document processing queue).

---

## 🏗️ Architecture Design

```text
  [ React SPA Client ] 
          │
          ▼ (HTTP / JWT)
  [ FastAPI Gateway API ] ───(Reads/Writes)───► [ PostgreSQL (Metadata) ]
          │
          ├─(Document Ingestion Queue)───► [ Celery Workers ]
          │                                      │ (Extraction & Chunking)
          │                                      ▼
          ├─(Generative Chat / Memory)───► [ OpenAI / Gemini API ]
          │                                      │ (Embeddings & Completion)
          │                                      ▼
          └─(Semantic Query)─────────────► [ Qdrant Vector DB ]
```

### Key Engineering Pillars
*   **Clean Architecture & Domain Separation:** Strict decoupling of API routers, domain logic, and infrastructural components (DB connections, third-party LLM clients, storage engines).
*   **Distributed Task Processing:** S3 document uploads are processed asynchronously via Celery workers to avoid blocking the API gateway loop.
*   **Stateless JWT Security & RBAC:** Complete role-based access control protecting standard user dashboards and administrative controls.
*   **Strict Typing & Linting:** Enforced static typing through MyPy and microsecond formatting/linting using Ruff.

---

## 📂 Repository Structure

```text
ai-document-search/
├── .github/
│   ├── workflows/            # GitHub Actions CI pipelines
│   ├── ISSUE_TEMPLATE/       # Professional issue reporting templates
│   └── pull_request_template.md
├── backend/
│   ├── app/
│   │   ├── api/              # API layer (Routers, Middleware, CORS)
│   │   ├── core/             # Cross-cutting concerns (Security, Settings, Logging)
│   │   ├── domain/           # Business/Domain logic (Pure Python services)
│   │   ├── infrastructure/   # I/O adapters (SQL DB, Vector DB, S3 Storage, LLM clients)
│   │   ├── schemas/          # Pydantic serialization & validation schemas
│   │   └── main.py           # Application entrypoint
│   ├── tests/                # Unit & Integration test suites (Pytest)
│   ├── pyproject.toml        # Ruff, MyPy, and Pytest configs
│   └── requirements.txt      # Production dependencies lock
├── docker-compose.yml        # Local infrastructure (Postgres, Redis, Qdrant)
├── CONTRIBUTING.md           # Developer guidelines & branching protocols
├── LICENSE                   # MIT License
└── README.md                 # System manual
```

---

## ⚙️ Local Infrastructure Setup

To spin up the external storage, message brokers, and vector databases needed by the platform, run:

```bash
docker-compose up -d
```

### Running Services
1.  **PostgreSQL (`localhost:5432`):** Primary relational data store for user management and document ingestion state metadata.
2.  **Redis (`localhost:6379`):** Asynchronous Celery broker and result backend.
3.  **Qdrant (`localhost:6333`):** Vector database used for storing and retrieving multi-dimensional document chunk embeddings.

---

## 🚀 Getting Started (Backend Development)

### 1. Prerequisite Requirements
Ensure you have **Python 3.11** and **Docker** installed locally.

### 2. Configure Environment Variables
Create a local configuration file in `/backend/.env` (ignored by git):

```env
# General Config
PROJECT_NAME="AI Document Search Platform"
ENVIRONMENT=development
SECRET_KEY="super_secure_development_only_secret_key"

# Database Configuration
DATABASE_URL="postgresql://ai_doc_user:ai_doc_password_secure@localhost:5432/ai_doc_db"

# Redis & Celery
REDIS_URL="redis://localhost:6379/0"

# Vector Database
QDRANT_HOST="localhost"
QDRANT_PORT=6333

# LLM Configurations
OPENAI_API_KEY="your-openai-api-key-here"
GEMINI_API_KEY="your-gemini-api-key-here"
```

### 3. Initialize Virtual Environment & Install Dependencies
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Running Validation Suites
Before making commits or proposing PRs, ensure you execute the validation pipeline locally:

```bash
# Linting & Formatting Check
ruff check .
ruff format --check .

# Strict Type Analysis
mypy .

# Run Tests
pytest
```
