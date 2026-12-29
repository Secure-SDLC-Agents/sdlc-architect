# Requirements: tasks-api

A public HTTP API. People register with an email address and a password, and manage their own task list.

## Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-001 | A person can register, confirm the email address, set up an authenticator app, sign in and sign out | Sign-in works only after the address is confirmed and the app is set up; after sign-out the session no longer works |
| FR-002 | A signed-in person can create, read, change and delete their own tasks | Each action works through the API and is visible in the next read |
| FR-003 | A person can set a new password with a link sent by email | The link works once and leads to a sign-in with the new password and the second factor |
| FR-004 | A signed-in person can delete their account | After the request, sign-in fails and the tasks can no longer be read |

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
| SEC-003 | Passwords have at least 12 characters and are checked against known leaked ones; sign-in attempts are limited to 5 per minute for each pair of account and network address; after 50 failures in an hour for one account from all addresses, each further attempt waits 10 seconds, so nobody can lock out another person | V6.2.1, V6.3.1 | Tests cover a short password, a leaked one, the sixth attempt and the wait |
| SEC-004 | Sessions are random, stored as a hash, end after 12 hours, and end when the password changes, also through a reset link | V7.2.3, V7.3.2, V7.4.1, V7.4.3 | Tests cover sign-out, the time limit, a password change and a reset |
| SEC-005 | Every task query filters by the signed-in person; there is no admin endpoint on the public address | V8.2.2 | A test reads, changes and deletes another person's task and gets status 404 |
| SEC-006 | Passwords are hashed with Argon2id; reset and confirmation tokens are random, work once, stored as a hash, and valid for 30 minutes | V11.4.2 | A test reads the database and finds no usable password or token |
| SEC-007 | All traffic from outside uses TLS 1.2 or later, and so does the mail connection | V12.1.1, V12.2.1 | The release check scans the address and refuses older versions |
| SEC-008 | The API uses a database role without schema rights; secrets come from the parameter store; the server has no open SSH port | V13.2.2, V13.3.1 | The deployment test lists the role's rights and the open ports |
| SEC-009 | Backups are encrypted, private and deleted after 14 days; an account's data leaves the database within 14 days after the person asks, so no copy is left after 30 days | V14.2.4 | The infrastructure check reads the bucket settings; a test deletes an account, moves the clock by 14 days and finds no row |
| SEC-010 | Dependencies are updated within 30 days after a high vulnerability is published | V15.1.1 | The scan on every pull request |
| SEC-011 | Security events are logged with person, time and result; request bodies, tokens and passwords are never logged; logs leave the server at once | V16.2.5, V16.3.1 | A test signs in and finds the event but not the password in the log |
| SEC-012 | Every response with a body is JSON and says so in its content type | V4.1.1 | A test checks the header of each endpoint, including errors |
| SEC-013 | Registration, sign-in and password reset answer the same whether the account exists or not, and send at most 3 mails per hour to one address | V2.4.1 | Tests compare the answers and send a fourth request |
| SEC-015 | Sign-in needs a second factor: a one-time code from an authenticator app. It is asked only after the right password, is valid for 30 seconds and works once; a wrong code counts as a failed attempt in SEC-003 | V6.3.3, V6.5.1, V6.5.5 | Tests sign in with the password only, with an old code, with the same code twice and with six wrong codes, and get no session |
| SEC-016 | The authenticator app is set up once, right after the address is confirmed, and only a correct code ends the setup. Its secret is stored encrypted with a key from the parameter store and is never shown again. A new app or new recovery codes need the password and a code | V7.5.1, V13.3.1 | Tests end the setup with a wrong code, ask for the secret again and change the app without a code, and each fails; a test reads the database and finds no usable secret |
| SEC-017 | The setup shows 10 recovery codes with 128 random bits each, once. Each works once in place of the one-time code and is stored as a hash | V6.5.1, V6.5.2 | Tests use a recovery code twice and get a session only the first time; a test reads the database and finds no usable code |
| SEC-018 | A link sent by email never replaces the second factor. Without the app and the recovery codes an account can only be deleted: the link starts the deletion after 7 days, and a sign-in stops it | V6.4.3, V6.4.4 | Tests sign in after a reset without a code and get no session, and stop a deletion with a sign-in |
| SEC-014 | Only the pipeline deploys, from a reviewed commit on `main`, with a short-lived identity; maintainers sign in to the cloud account with a second factor | V13.2.1 | The release check reads the deployment role and the account settings |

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
| Email address, password hash, authenticator secret, hashes of the recovery codes | confidential | yes | Until the account is deleted, then at most 14 days in the database and 14 in backups |
| Tasks | confidential | yes | Until deleted, then 14 days in backups |
| Security log | internal | yes | 90 days |

## Out of scope

Sharing a list with other people.

## Open questions

None.
