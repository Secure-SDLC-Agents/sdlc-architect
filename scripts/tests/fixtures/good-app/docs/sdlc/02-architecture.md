# Architecture: tasks-api

One API process and one database on one server, behind a reverse proxy.

```mermaid
flowchart LR
  person([Person]) -->|DF-001| proxy
  subgraph server[Server]
    proxy[Reverse proxy] -->|DF-002| api[API]
    api -->|DF-003| db[(Database)]
    backup[Backup job] -->|DF-005| db
  end
  api -->|DF-004| mail[Mail provider]
  backup -->|DF-006| store[(Backup store)]
```

## Components

| Component | Kind | Responsibility | Trust zone |
|---|---|---|---|
| Person | external | Uses the API with a browser or a mobile client | internet |
| Reverse proxy | process | Ends TLS, limits the size and rate of requests | edge |
| API | process | Business rules, sessions, access checks | server |
| Database | store | Accounts, sessions, tasks | server |
| Backup job | process | One encrypted dump every night | server |
| Backup store | store | Keeps dumps for 35 days | cloud account |
| Mail provider | external | Delivers the reset link | third party |

## Data flows

| ID | From | To | Data | Protection |
|---|---|---|---|---|
| DF-001 | Person | Reverse proxy | Credentials, session token in a header, tasks | TLS 1.2 or later; request size and rate limits |
| DF-002 | Reverse proxy | API | The same requests | Private container network; the API port is not published |
| DF-003 | API | Database | Accounts, sessions, tasks | Own role with rights on rows only; parameters in every query |
| DF-004 | API | Mail provider | Email address, reset link | TLS; the link is valid for 30 minutes and works once |
| DF-005 | Backup job | Database | Full dump | Role that can only read |
| DF-006 | Backup job | Backup store | Encrypted dump | TLS; the server may add dumps but not read or delete them |

## Requirement coverage

| Requirement | Met by |
|---|---|
| NFR-001 | An index on the owner of a task; a page size of at most 100 |
| NFR-002 | Backup job, Backup store, and the restore runbook |
| SEC-001, SEC-002, SEC-005 | API: one data layer that takes the person's id as a required argument |
| SEC-012 | API: one function writes every response |
| SEC-003 | Reverse proxy limits requests for each address; the API limits attempts for each account |
| SEC-004, SEC-006 | API and Database ([ADR 0001](adr/0001-sessions-in-the-database.md)) |
| SEC-007 | Reverse proxy; mail client settings of the API |
| SEC-008 | Database roles; parameter store; access to the server only through the cloud's session service |
| SEC-009 | Backup store settings; a delete job in the API |
| SEC-010 | The pipeline |
| SEC-011 | The API's logger with a list of allowed fields; logs go to the cloud's log service |
