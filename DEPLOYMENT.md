# Enterprise Production Deployment Guide 🚀🌐

This guide outlines the production deployment topology, security compliance controls, and container scaling strategies for the **AI Document Search Platform**.

---

## 🏗️ Deployment Topology

In a production environment, the platform operates as a secure, distributed multi-container topology, decoupled from local development filesystems:

```text
       [ Public Client Traffic ] 
                   │
                   ▼ (HTTPS - Port 443)
        [ Nginx Reverse Proxy ] (Serves React Built Static SPA / Acts as API Router)
         ├── /         ──► [ React Built HTML/JS/CSS Assets ]
         └── /api/v1   ──► [ FastAPI Gunicorn Gateway Workers ] (Port 8000)
                              │
             ┌────────────────┴────────────────┐
             ▼ (TCP)                           ▼ (TCP)
    [ PostgreSQL Cluster ]             [ Redis Task Broker ]
      (Primary / Replicas)               (Celery Broker & Result Store)
                                               │
                                               ▼
                                       [ Celery Workers ]
                                        (Text Parsers & LLM Embedders)
                                               │
                                               ▼
                                      [ Qdrant Cluster ]
                                        (Vector Databases)
```

---

## 🔒 Production Security Compliance Checklist

1.  **Non-Root Execution:** Containerized runners execute processes as a restricted user (`appuser` with UID `8888`) to safeguard host systems against privilege escalations.
2.  **Stateless API Security:** Disable Interactive FastAPI Swagger docs (`/docs` and `/redoc`) in production by ensuring `ENVIRONMENT` is set to `production`.
3.  **Strict Secrets Rotation:** Under no circumstances should development secrets (`super_secure_development_only_secret_key`) be deployed in staging or production. Ensure all environment secrets are injected via a cloud parameter store (AWS Secrets Manager, Azure Key Vault, HashiCorp Vault).

---

## 📦 Container Scaffolding

The codebase includes production-optimized Docker configurations:

### 1. Backend Gateway Container (`/backend/Dockerfile`)
Leverages a secure **multi-stage build** to separate compiler build-tools from final runtimes, reducing runner images to under 150MB:
```bash
docker build -t aidoc-backend:latest ./backend
```

### 2. Frontend Nginx Container (`/frontend/Dockerfile`)
Leverages a multi-stage node builder to compile TypeScript SPA assets, serving the resulting production build through a lightweight Alpine Nginx server configured as a reverse proxy:
```bash
docker build -t aidoc-frontend:latest ./frontend
```

---

## ⚙️ Staging/Production Environment Variables

Verify that your deployment orchestrator (Kubernetes, AWS ECS, Docker Swarm) injects the following properties:

| Key | Example Production Value | Purpose |
| --- | ------------------------ | ------- |
| `ENVIRONMENT` | `production` | Disables developer routes, table auto-creations, and logger verbosities. |
| `SECRET_KEY` | `p@ss_sh@256_strong_secret_rotations_required` | Salt key for generating stateless user session JWT tokens. |
| `DATABASE_URL` | `postgresql://prod_user:prod_pass@database-host:5432/prod_db` | Connection pool link pointing to horizontal PostgreSQL clusters. |
| `REDIS_URL` | `redis://redis-broker-host:6379/0` | Cluster broker for queuing asynchronous parsing tasks. |
| `QDRANT_HOST` | `qdrant-cluster-lb` | Port host pointing to dedicated vector storage nodes. |
| `OPENAI_API_KEY` | `sk-proj-...` | Secure Cloud API key for vector and text generations. |

---

## 📈 Scalability & High Availability Guidance

*   **Celery Workers Scaling:** Scale Celery worker instances horizontally by increasing replicas:
    ```bash
    # Example scaling horizontally via Docker Compose
    docker-compose up -d --scale celery_worker=4
    ```
*   **Vector Database (Qdrant):** Configure Qdrant in **Cluster Mode** using multi-raft consensus to distribute document search query loads across replica nodes. Set `QDRANT_PORT=6334` to utilize high-performance **gRPC channels** for lightning-fast vector similarity searches.
