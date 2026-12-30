# Architecture and trust boundaries

## Operational flow (editable Mermaid diagram)

```mermaid
flowchart LR
  C["Browser: fictional product + session"] --> E["Nginx edge :8088 loopback<br/>Rate/body/method guards"]
  E --> A["FastAPI<br/>Auth, validation, idempotency"]
  A -->|"atomic reserve + job + outbox"| P[("PostgreSQL<br/>RLS, ledger, jobs")]
  D["Durable outbox dispatcher"] --> P
  D --> R[("Redis queue")]
  R --> W["Celery worker<br/>30s simulation"]
  W -->|"atomic finalization"| P
  C <-->|"202 job ID; poll status"| E
  S["Synthetic frontend canary"] --> E
  M["Prometheus metrics / alert rules"] --> A
  M --> S
  G["Grafana dashboard"] --> M
```

## Security boundaries

```mermaid
flowchart LR
  subgraph U["Untrusted user boundary"]
    B["Browser / automated client<br/>No model prompt, no DB secret"]
  end
  subgraph EB["Loopback edge boundary"]
    N["Nginx<br/>rate limit, 16KB body cap,<br/>block debug and metrics"]
  end
  subgraph AB["Application boundary"]
    API["API: signed expiring session<br/>RBAC, validation, scoped IDs,<br/>per-user quota"]
  end
  subgraph PB["Private services / no host ports"]
    DB[("Postgres: separate non-owner<br/>API and worker roles, FORCE RLS")]
    Q[("Redis broker / fixed-window limits")]
    W["Worker: lease token, ledger<br/>idempotent completion"]
  end
  subgraph OB["Operator-only monitoring (loopback)"]
    P["Prometheus"] --> G["Grafana"]
  end
  B --> N --> API
  API --> DB
  API --> Q
  Q --> W --> DB
  P --> API
```

The application role cannot SELECT account credential rows and can only see its own wallet/job/ledger records, enforced by DB role and session scoping. The worker is a trusted internal principal scoped to necessary job, wallet and ledger operations across synthetic users; it cannot read login credentials. PostgreSQL and Redis are private Docker networks. Production would additionally need TLS, isolated secrets management, managed bot controls, encrypted storage, separate per-service identities, backup/recovery and security review.
