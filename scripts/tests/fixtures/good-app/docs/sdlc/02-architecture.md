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
  api -->|DF-007| logs[(Log service)]
  params[(Parameter store)] -->|DF-008| api
  pipeline[Pipeline] -->|DF-009| server
  maintainer([Maintainer]) -->|DF-010| server
```

## Components

| Component | Kind | Responsibility | Trust zone |
|---|---|---|---|
| Person | external | Uses the API with a mobile or command-line client | internet |
| Reverse proxy | process | Ends TLS, limits the size and rate of requests | edge |
| API | process | Business rules, sessions, access checks | server |
| Database | store | Accounts, sessions, tasks | server |
| Backup job | process | One encrypted dump every night | server |
| Backup store | store | Keeps dumps for 14 days; the key stays in the parameter store | cloud account |
| Mail provider | external | Delivers the confirmation and reset links | third party |
| Log service | store | Security events for 90 days; the server can add events but not change them | cloud account |
| Parameter store | store | Database and mail credentials, backup key | cloud account |
| Pipeline | process | Tests, scans and deploys a reviewed commit | build service |
| Maintainer | external | Repairs the server and restores a backup | cloud account |

## Data flows

| ID | From | To | Data | Protection |
|---|---|---|---|---|
| DF-001 | Person | Reverse proxy | Credentials, one-time and recovery codes, session token in a header, tasks | TLS 1.2 or later; request size and rate limits |
| DF-002 | Reverse proxy | API | The same requests | Private container network; the API port is not published |
| DF-003 | API | Database | Accounts, sessions, tasks | Own role with rights on rows only; parameters in every query |
| DF-004 | API | Mail provider | Email address; links to confirm the address, reset the password or delete the account | TLS; each link is valid for 30 minutes and works once |
| DF-005 | Backup job | Database | Full dump | Role that can only read |
| DF-006 | Backup job | Backup store | Encrypted dump | TLS; the server may add dumps but not read, replace or delete them |
| DF-007 | API | Log service | Security events without bodies, tokens or passwords | TLS; the server's role can only add events |
| DF-008 | Parameter store | API | Database and mail credentials, the key for authenticator secrets | TLS; the server's role reads only its own parameters |
| DF-009 | Pipeline | API | The new release | TLS; short-lived identity that only the `main` branch can use |
| DF-010 | Maintainer | API | Commands on the server | The cloud's session service with a second factor; every session is logged; no open SSH port |

## Requirement coverage

| Requirement | Met by |
|---|---|
| NFR-001 | An index on the owner of a task; a page size of at most 100 |
| NFR-002 | Backup job, Backup store, an alert when a night has no dump, and the restore runbook |
| SEC-001, SEC-002, SEC-005 | API: one data layer that takes the person's id as a required argument |
| SEC-012 | API: one function writes every response |
| SEC-003, SEC-015 | The API: a local list of leaked passwords, counters for each pair of account and address and for each account, and the check of the one-time code with the time of the last one used |
| SEC-016, SEC-017 | The API: it encrypts the authenticator secret before it is stored, and keeps only hashes of the recovery codes; Parameter store: the key |
| SEC-018 | The API: a reset ends in a normal sign-in; a daily job deletes accounts 7 days after the link was used |
| SEC-004, SEC-006 | API and Database ([ADR 0001](adr/0001-sessions-in-the-database.md)) |
| SEC-007 | Reverse proxy; mail client settings of the API |
| SEC-008 | Database roles; parameter store; access to the server only through the cloud's session service |
| SEC-009 | Backup store settings; a delete job in the API |
| SEC-010 | The pipeline |
| SEC-011 | The API's logger with a list of allowed fields; Log service |
| SEC-013 | API: a counter for each mail address, and one answer for both cases |
| SEC-014 | Pipeline; the cloud account's settings |
