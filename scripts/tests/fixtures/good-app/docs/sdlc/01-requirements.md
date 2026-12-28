# Requirements: tasks-api

A public HTTP API. People register with an email address and a password, and manage their own task list.

## Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-001 | A person can register, sign in and sign out | Sign-in works after registration; after sign-out the session no longer works |
| FR-002 | A signed-in person can create, read, change and delete their own tasks | Each action works through the API and is visible in the next read |
| FR-003 | A person can set a new password with a link sent by email | The link works once and leads to a sign-in with the new password |

## Quality requirements

| ID | Quality | Requirement | Target | Measured by |
|---|---|---|---|---|
| NFR-001 | Performance efficiency | Reading a task list is fast | 95 % of requests below 200 ms at 20 requests per second | Load test in CI before a release |
| NFR-002 | Reliability | Data survives the loss of the server | Restore within 4 hours, at most 24 hours of data lost | Restore test every 3 months |

## Security requirements

ASVS level: 2

| ID | Requirement | ASVS | Acceptance criteria |
|---|---|---|---|
| SEC-001 | Database queries take input only as parameters | V1.2.4 | A test sends SQL in each text field and it is stored as text |
| SEC-002 | Every request body is validated against a schema, and unknown fields are refused | V2.2.1, V2.2.2, V15.3.3 | Tests send a wrong type and an extra field and get status 400 |
| SEC-003 | Passwords have at least 12 characters and are checked against known leaked ones; sign-in attempts are limited to 5 per minute for each account and address | V6.2.1, V6.3.1 | Tests cover a short password, a leaked one and the sixth attempt |
| SEC-004 | Sessions are random, stored as a hash, end after 12 hours, and end when the password changes | V7.2.3, V7.3.2, V7.4.1, V7.4.3 | Tests cover sign-out, the time limit and a password change |
| SEC-005 | Every task query filters by the signed-in person; there is no admin endpoint on the public address | V8.2.2 | A test reads, changes and deletes another person's task and gets status 404 |
| SEC-006 | Passwords are hashed with Argon2id; reset tokens are random, stored as a hash, and valid for 30 minutes | V11.4.2 | A test reads the database and finds no usable password or token |
| SEC-007 | All traffic from outside uses TLS 1.2 or later, and so does the mail connection | V12.1.1, V12.2.1 | The release check scans the address and refuses older versions |
| SEC-008 | The API uses a database role without schema rights; secrets come from the parameter store; the server has no open SSH port | V13.2.2, V13.3.1 | The deployment test lists the role's rights and the open ports |
| SEC-009 | Backups are encrypted, private and deleted after 35 days; an account's data is deleted within 30 days after the person asks | V14.2.4 | The infrastructure check reads the bucket settings; a test deletes an account |
| SEC-010 | Dependencies are updated within 30 days after a high vulnerability is published | V15.1.1 | The scan on every pull request |
| SEC-011 | Security events are logged with person, time and result; request bodies, tokens and passwords are never logged; logs leave the server at once | V16.2.5, V16.3.1 | A test signs in and finds the event but not the password in the log |
| SEC-012 | Every response with a body is JSON and says so in its content type | V4.1.1 | A test checks the header of each endpoint, including errors |

## ASVS chapters

| Chapter | Applies | Reason |
|---|---|---|
| V1 | yes | SQL and JSON |
| V2 | yes | Input from the internet |
| V3 | no | There is no web page, and the session token travels in a header, not in a cookie |
| V4 | yes | HTTP API |
| V5 | no | There is no file upload or download |
| V6 | yes | Own accounts with a password |
| V7 | yes | Sessions |
| V8 | yes | Each person sees only their own tasks |
| V9 | no | Sessions are not self-contained tokens |
| V10 | no | No OAuth or OpenID Connect |
| V11 | yes | Password hashes and random tokens |
| V12 | yes | Public address |
| V13 | yes | Database role and secrets |
| V14 | yes | Email addresses and tasks are personal data |
| V15 | yes | Third-party packages |
| V16 | yes | Security events |
| V17 | no | No WebRTC |

## Data

| Data | Classification | Personal data | Retention |
|---|---|---|---|
| Email address, password hash | confidential | yes | Until the account is deleted, then 30 days |
| Tasks | confidential | yes | Until deleted, then 35 days in backups |
| Security log | internal | yes | 90 days |

## Out of scope

Sharing a list with other people.

## Open questions

None.
