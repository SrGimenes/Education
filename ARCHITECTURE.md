# MDS ADMIN — Arquitetura de Microsserviços

## 1. Visão Geral

Reimplementação do MDS ADMIN (sistema de manutenção industrial e inventário) usando uma arquitetura de microsserviços event-driven, substituindo o monolito atual (HTML + Flask) por serviços independentes, containerizados e escaláveis.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENTS                                      │
│   React SPA (Web)  ·  Mobile PWA  ·  Shop Floor Tablet             │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ HTTPS
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      API GATEWAY (Kong / Traefik)                    │
│  Rate Limiting · JWT Validation · Routing · CORS · Request Logging   │
└────┬─────────┬──────────┬──────────┬──────────┬─────────────────────┘
     │         │          │          │          │
     ▼         ▼          ▼          ▼          ▼
┌────────┐┌────────┐┌──────────┐┌────────┐┌──────────┐
│  AUTH  ││ MAINT  ││INVENTORY ││TICKETS ││NOTIFICA- │
│SERVICE ││SERVICE ││ SERVICE  ││SERVICE ││  TIONS   │
└───┬────┘└───┬────┘└────┬─────┘└───┬────┘└────┬─────┘
    │         │          │          │          │
    │         ▼          ▼          ▼          │
    │    ┌─────────────────────────────────┐   │
    │    │      MESSAGE BROKER (RabbitMQ)  │◄──┘
    │    │   Events: task.completed,       │
    │    │   stock.updated, ticket.opened  │
    │    └─────────────────────────────────┘
    │         │          │          │
    ▼         ▼          ▼          ▼
┌────────┐┌────────┐┌────────┐┌────────┐
│Postgres││Postgres││Postgres││Postgres│
│ (auth) ││(maint) ││ (inv)  ││(ticket)│
└────────┘└────────┘└────────┘└────────┘
```

---

## 2. Bounded Contexts (Domain-Driven Design)

Cada microsserviço é um bounded context isolado com seu próprio banco de dados (Database-per-Service pattern).

| Domínio | Serviço | Responsabilidade |
|---|---|---|
| **Identidade** | `auth-service` | Login, JWT, RBAC (Manager/Maintenance/Supervisor/Visitor) |
| **Manutenção** | `maintenance-service` | Linhas, máquinas, tarefas, due dates, histórico, geração de checklists Word |
| **Inventário** | `inventory-service` | Peças sobressalentes, stock, custos, reorder alerts, attachments |
| **Tickets** | `ticket-service` | Abertura, atribuição, fechamento, fotos, prioridades |
| **Notificações** | `notification-service` | Alertas push, email, WebSocket para real-time updates |

---

## 3. Stack Tecnológica

### Backend (por serviço)
- **Framework:** FastAPI (Python 3.12+) — async nativo, tipagem forte, OpenAPI auto-gerado
- **ORM:** SQLAlchemy 2.0 (async) + Alembic para migrations
- **Banco:** PostgreSQL 16 (um por serviço)
- **Message Broker:** RabbitMQ (com aio-pika para consumers async)
- **Cache:** Redis — sessões, cache de queries frequentes, rate limiting
- **Object Storage:** MinIO (S3-compatible) — fotos de tickets, PDFs, attachments

### Frontend
- **Framework:** React 18 + TypeScript
- **State:** Zustand (leve, sem boilerplate)
- **UI:** Shadcn/ui + Tailwind CSS (substitui Bootstrap)
- **Real-time:** WebSocket via Socket.IO
- **HTTP:** Axios com interceptors para JWT refresh

### Infraestrutura
- **Containers:** Docker + Docker Compose (dev) / Kubernetes (prod)
- **API Gateway:** Traefik (auto-discovery de containers) ou Kong
- **CI/CD:** GitHub Actions
- **Observabilidade:** OpenTelemetry + Grafana + Loki (logs) + Prometheus (métricas)

---

## 4. Detalhamento dos Serviços

### 4.1 Auth Service
```
POST /auth/login          → retorna JWT (access + refresh token)
POST /auth/refresh        → renova access token
GET  /auth/me             → dados do usuário autenticado
GET  /auth/roles          → lista roles disponíveis
```

- JWT com claims: `{ sub, role, permissions[], exp }`
- Permissions granulares:
  - `maintenance:read`, `maintenance:write`, `maintenance:complete`
  - `inventory:read`, `inventory:write`
  - `tickets:read`, `tickets:write`, `tickets:close`
- Passwords com bcrypt, rate limiting no login

**Role → Permissions mapping:**
| Role | Permissions |
|---|---|
| MANAGER | ALL |
| MAINTENANCE | maintenance:read, maintenance:write, inventory:read, inventory:write, tickets:read, tickets:write |
| SUPERVISOR | maintenance:read, tickets:read, tickets:write |
| VISITOR | maintenance:read, tickets:read |

### 4.2 Maintenance Service
```
GET  /lines                          → lista linhas de produção
GET  /lines/{line}/machines          → máquinas da linha
GET  /machines/{id}/tasks            → tarefas de manutenção
GET  /tasks/expired                  → tarefas vencidas (critical)
POST /tasks/{id}/report-done         → operador marca como feita
POST /tasks/{id}/complete            → manager confirma + gera checklist
GET  /history                        → log de intervenções
GET  /history/export                 → export CSV/PDF
```

**Eventos emitidos:**
- `task.reported` → Notification Service avisa o Manager
- `task.completed` → Notification Service avisa a equipe, History é atualizado
- `task.expired` → Cron job diário detecta e emite, Notification Service alerta

**Modelo de dados:**
```
ProductionLine: id, name, location
Machine: id, line_id, name, status
MaintenanceTask: id, machine_id, part, activity, frequency_days, last_done, due_date
TaskCompletion: id, task_id, completed_by, completed_at, notes, checklist_file_url
```

### 4.3 Inventory Service
```
GET    /parts                        → lista com filtros, paginação
GET    /parts/{part_no}              → detalhe
POST   /parts                        → adicionar peça (Manager)
PATCH  /parts/{part_no}/stock        → { action: "receive"|"use", qty }
GET    /parts/report                 → valor total, alertas de reorder
GET    /parts/{part_no}/movements    → histórico de movimentações
```

**Eventos emitidos:**
- `stock.low` → quando qty cai abaixo do reorder limit
- `stock.updated` → para auditoria

**Modelo de dados:**
```
SparePart: id, part_no, part_name, supplier, shelf, unit_cost, reorder_limit
StockMovement: id, part_id, action, qty, balance_after, performed_by, timestamp
Attachment: id, part_id, file_url, file_type
```

### 4.4 Ticket Service
```
GET    /tickets                      → lista (filtros: status, priority, line)
POST   /tickets                      → abrir ticket (multipart com fotos)
PATCH  /tickets/{id}                 → atualizar status (OPEN→CLOSED)
GET    /tickets/{id}/timeline        → histórico de mudanças do ticket
```

**Eventos emitidos:**
- `ticket.opened` → Notification Service avisa Managers
- `ticket.closed` → Notification Service avisa criador

**Modelo de dados:**
```
Ticket: id, line, machine, description, priority, status, creator_role, created_at, closed_at, closed_by
TicketPhoto: id, ticket_id, file_url
TicketEvent: id, ticket_id, event_type, actor, timestamp, data_json
```

### 4.5 Notification Service
```
GET  /notifications                  → lista notificações do usuário
POST /notifications/mark-read        → marca como lida
WS   /ws/notifications               → WebSocket real-time
```

- Consome eventos do RabbitMQ e despacha via:
  - WebSocket (dashboard em tempo real)
  - Email (tarefas críticas expiradas)
  - Push notification (PWA)

---

## 5. Comunicação entre Serviços

### Síncrona (REST)
Apenas para o API Gateway → Serviço. Serviços **nunca** chamam outros serviços diretamente via HTTP.

### Assíncrona (Eventos via RabbitMQ)
Toda comunicação inter-serviço é via eventos. Padrão: topic exchange.

```
Exchange: mds.events
Routing keys:
  maintenance.task.reported
  maintenance.task.completed
  maintenance.task.expired
  inventory.stock.updated
  inventory.stock.low
  tickets.ticket.opened
  tickets.ticket.closed
```

Cada serviço publica eventos no exchange e consome apenas os que precisa. Isso garante **loose coupling** — se o Notification Service cair, os outros continuam funcionando normalmente.

---

## 6. Estrutura de Pastas (Monorepo)

```
mds-admin/
├── docker-compose.yml
├── docker-compose.prod.yml
├── .github/
│   └── workflows/
│       ├── ci.yml                    # lint + test em cada PR
│       └── deploy.yml                # build + push images + deploy
│
├── gateway/
│   └── traefik.yml                   # configuração do API Gateway
│
├── services/
│   ├── auth/
│   │   ├── Dockerfile
│   │   ├── pyproject.toml
│   │   ├── alembic/
│   │   ├── app/
│   │   │   ├── main.py              # FastAPI app
│   │   │   ├── config.py            # settings via pydantic-settings
│   │   │   ├── domain/
│   │   │   │   ├── models.py        # SQLAlchemy models
│   │   │   │   └── schemas.py       # Pydantic DTOs
│   │   │   ├── api/
│   │   │   │   └── routes.py        # endpoints
│   │   │   ├── services/
│   │   │   │   └── auth_service.py  # business logic
│   │   │   └── infrastructure/
│   │   │       ├── database.py      # async engine + session
│   │   │       └── security.py      # JWT, bcrypt
│   │   └── tests/
│   │
│   ├── maintenance/
│   │   ├── Dockerfile
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── domain/
│   │   │   ├── api/
│   │   │   ├── services/
│   │   │   ├── events/
│   │   │   │   ├── publisher.py     # publica no RabbitMQ
│   │   │   │   └── consumer.py      # consome eventos
│   │   │   └── infrastructure/
│   │   │       ├── database.py
│   │   │       └── word_generator.py # gera checklists .docx
│   │   └── tests/
│   │
│   ├── inventory/
│   │   └── (mesma estrutura)
│   │
│   ├── tickets/
│   │   └── (mesma estrutura)
│   │
│   └── notifications/
│       └── (mesma estrutura + websocket handler)
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tsconfig.json
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api/                     # axios clients por domínio
│   │   ├── stores/                  # zustand stores
│   │   ├── hooks/                   # custom hooks
│   │   ├── components/
│   │   │   ├── layout/              # Sidebar, Header
│   │   │   ├── maintenance/         # TaskCard, CriticalDashboard
│   │   │   ├── inventory/           # PartsTable, StockControls
│   │   │   ├── tickets/             # TicketCard, NewTicketForm
│   │   │   └── shared/              # Badge, Modal, FilterBox
│   │   ├── pages/
│   │   │   ├── LoginPage.tsx
│   │   │   ├── LinesPage.tsx
│   │   │   ├── CriticalPage.tsx
│   │   │   ├── InventoryPage.tsx
│   │   │   ├── HistoryPage.tsx
│   │   │   └── TicketsPage.tsx
│   │   └── lib/
│   │       ├── auth.ts              # JWT storage + refresh
│   │       └── websocket.ts         # conexão WS
│   └── public/
│
└── shared/
    └── event-schemas/               # JSON schemas dos eventos (contrato)
        ├── task-completed.json
        ├── stock-updated.json
        └── ticket-opened.json
```

---

## 7. Docker Compose (Desenvolvimento)

```yaml
services:
  # --- Infraestrutura ---
  postgres-auth:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: auth_db
      POSTGRES_USER: mds
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: [pgdata-auth:/var/lib/postgresql/data]

  postgres-maintenance:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: maintenance_db
      POSTGRES_USER: mds
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: [pgdata-maint:/var/lib/postgresql/data]

  postgres-inventory:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: inventory_db
      POSTGRES_USER: mds
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: [pgdata-inv:/var/lib/postgresql/data]

  postgres-tickets:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: tickets_db
      POSTGRES_USER: mds
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: [pgdata-tickets:/var/lib/postgresql/data]

  rabbitmq:
    image: rabbitmq:3-management-alpine
    ports: ["5672:5672", "15672:15672"]

  redis:
    image: redis:7-alpine

  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]

  # --- Serviços ---
  auth-service:
    build: ./services/auth
    environment:
      DATABASE_URL: postgresql+asyncpg://mds:${DB_PASSWORD}@postgres-auth/auth_db
      JWT_SECRET: ${JWT_SECRET}
      REDIS_URL: redis://redis:6379/0
    depends_on: [postgres-auth, redis]
    labels:
      - "traefik.http.routers.auth.rule=PathPrefix(`/api/auth`)"

  maintenance-service:
    build: ./services/maintenance
    environment:
      DATABASE_URL: postgresql+asyncpg://mds:${DB_PASSWORD}@postgres-maintenance/maintenance_db
      RABBITMQ_URL: amqp://guest:guest@rabbitmq/
      REDIS_URL: redis://redis:6379/1
    depends_on: [postgres-maintenance, rabbitmq, redis]
    labels:
      - "traefik.http.routers.maint.rule=PathPrefix(`/api/lines`) || PathPrefix(`/api/machines`) || PathPrefix(`/api/tasks`) || PathPrefix(`/api/history`)"

  inventory-service:
    build: ./services/inventory
    environment:
      DATABASE_URL: postgresql+asyncpg://mds:${DB_PASSWORD}@postgres-inventory/inventory_db
      RABBITMQ_URL: amqp://guest:guest@rabbitmq/
      MINIO_ENDPOINT: minio:9000
    depends_on: [postgres-inventory, rabbitmq, minio]
    labels:
      - "traefik.http.routers.inv.rule=PathPrefix(`/api/parts`)"

  ticket-service:
    build: ./services/tickets
    environment:
      DATABASE_URL: postgresql+asyncpg://mds:${DB_PASSWORD}@postgres-tickets/tickets_db
      RABBITMQ_URL: amqp://guest:guest@rabbitmq/
      MINIO_ENDPOINT: minio:9000
    depends_on: [postgres-tickets, rabbitmq, minio]
    labels:
      - "traefik.http.routers.tickets.rule=PathPrefix(`/api/tickets`)"

  notification-service:
    build: ./services/notifications
    environment:
      RABBITMQ_URL: amqp://guest:guest@rabbitmq/
      REDIS_URL: redis://redis:6379/2
    depends_on: [rabbitmq, redis]
    labels:
      - "traefik.http.routers.notif.rule=PathPrefix(`/api/notifications`) || PathPrefix(`/ws`)"

  # --- Frontend + Gateway ---
  frontend:
    build: ./frontend
    labels:
      - "traefik.http.routers.frontend.rule=PathPrefix(`/`)"

  traefik:
    image: traefik:v3
    command:
      - "--providers.docker=true"
      - "--entrypoints.web.address=:80"
    ports: ["80:80"]
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro

volumes:
  pgdata-auth:
  pgdata-maint:
  pgdata-inv:
  pgdata-tickets:
```

---

## 8. Fluxos Principais

### 8.1 Login
```
Client → Gateway → auth-service → valida credenciais → retorna JWT
Client armazena JWT no memory (não localStorage) + refresh token em httpOnly cookie
```

### 8.2 Operador marca tarefa como feita
```
Client → Gateway (valida JWT) → maintenance-service POST /tasks/{id}/report-done
  → Salva no DB (status: REPORTED)
  → Publica evento: maintenance.task.reported
  → notification-service consome → envia WebSocket para Managers online
```

### 8.3 Manager completa tarefa oficialmente
```
Client → Gateway → maintenance-service POST /tasks/{id}/complete
  → Atualiza due_date (last_done + frequency)
  → Gera .docx checklist → upload MinIO → retorna URL
  → Publica evento: maintenance.task.completed
  → notification-service consome → notifica equipe
```

### 8.4 Stock cai abaixo do reorder limit
```
inventory-service PATCH /parts/{id}/stock
  → Atualiza stock, cria StockMovement
  → Se new_balance < reorder_limit:
    → Publica evento: inventory.stock.low
    → notification-service → email para Manager + alerta no dashboard
```

---

## 9. Migração de Dados

O sistema atual usa Google Sheets como backend. Estratégia de migração:

1. **Script de migração** (`scripts/migrate_from_sheets.py`):
   - Lê dados do Google Sheets via API
   - Transforma para os novos schemas
   - Insere nos respectivos bancos PostgreSQL
2. **Período de transição**: manter endpoint `/api/refresh_cache` no maintenance-service que sincroniza do Sheets (read-only) até migração completa
3. **Cutover**: desativar sync, Sheets vira backup read-only

---

## 10. Segurança

- JWT com expiração curta (15min access, 7d refresh)
- RBAC enforced no API Gateway (middleware) + validação no serviço
- HTTPS obrigatório (TLS termination no Gateway)
- Input validation via Pydantic em todos os endpoints
- File upload: validação de MIME type + tamanho máximo (5MB)
- Rate limiting: 100 req/min por IP no Gateway
- Secrets via environment variables (nunca hardcoded)
- Audit log: toda ação de escrita gera evento rastreável

---

## 11. Observabilidade

```
                    ┌──────────────┐
                    │   Grafana    │ ← Dashboards
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌─────────┐
        │Prometheus│ │   Loki   │ │  Tempo  │
        │ Métricas │ │   Logs   │ │ Traces  │
        └──────────┘ └──────────┘ └─────────┘
              ▲            ▲            ▲
              └────────────┼────────────┘
                           │
                  OpenTelemetry SDK
                  (em cada serviço)
```

- **Métricas**: latência p50/p95/p99, taxa de erro, requests/sec por serviço
- **Logs**: structured JSON, correlação por trace_id
- **Traces**: distributed tracing end-to-end (request → gateway → service → DB → response)
- **Alertas**: task expirada sem ação em 24h, serviço down, stock crítico

---

## 12. Ordem de Implementação

| Fase | Escopo | Duração estimada |
|---|---|---|
| **1** | Infraestrutura Docker + auth-service + frontend login | 1 semana |
| **2** | maintenance-service (linhas, máquinas, tarefas, critical) | 1-2 semanas |
| **3** | inventory-service + frontend inventory | 1 semana |
| **4** | ticket-service + frontend tickets | 1 semana |
| **5** | notification-service + WebSocket real-time | 1 semana |
| **6** | Migração Google Sheets → PostgreSQL | 2-3 dias |
| **7** | Observabilidade (Grafana stack) + CI/CD | 3-4 dias |
| **8** | Testes E2E + hardening de segurança + deploy prod | 1 semana |

**Total estimado: 6-8 semanas** para um desenvolvedor.

---

## 13. Decisões Arquiteturais (ADRs resumidos)

| Decisão | Justificativa |
|---|---|
| **FastAPI sobre Flask** | Async nativo, tipagem, OpenAPI automático, melhor performance para I/O bound |
| **Database-per-service** | Isolamento total, cada serviço escala independentemente, sem acoplamento de schema |
| **RabbitMQ sobre Kafka** | Escala do projeto não justifica Kafka; RabbitMQ é mais simples para routing por tópico e acknowledgment |
| **React sobre HTML monolítico** | Componentização, state management, roteamento client-side, melhor DX |
| **Traefik sobre Nginx** | Auto-discovery de containers Docker, configuração via labels, dashboard built-in |
| **Monorepo** | Projeto de escala média; facilita refactoring cross-service, CI unificado, shared schemas |
| **PostgreSQL sobre MongoDB** | Dados altamente relacionais (linhas→máquinas→tarefas), integridade referencial importante |

---

*Documento gerado em 2026-04-19. Baseado em análise do sistema MDS ADMIN existente.*

*Content was rephrased for compliance with licensing restrictions.*

References:
- [clickmaint.com - Microservice CMMS Platforms](https://www.clickmaint.com/blog/microservice-cmms-platforms)
- [jaysingh.dev - Building Event-Driven Microservices with FastAPI](https://www.jaysingh.dev/blog/building-fastapi-microservices/)
- [orchestrator.dev - FastAPI Best Practices 2025](https://orchestrator.dev/blog/2025-1-30-fastapi-production-patterns)
- [turbodocx.com - Event-Driven Microservices Guide 2026](https://www.turbodocx.com/blog/microservices-event-driven-architecture)
