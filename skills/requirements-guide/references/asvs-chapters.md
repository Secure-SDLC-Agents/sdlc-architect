# ASVS 5.0 chapters: when they apply

The wording here is ours. The standard is at <https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en>.

| Chapter | Topic | Applies when the app … | Decide with the owner |
|---|---|---|---|
| V1 | Encoding and sanitization | builds SQL, HTML, shell commands, or parses JSON or XML from outside | – |
| V2 | Validation and business logic | takes any input | Limits per person: amounts, counts, speed |
| V3 | Web frontend | serves HTML, or uses cookies in a browser | Which browsers; which outside scripts |
| V4 | API and web service | has an HTTP, GraphQL or WebSocket interface | Who may call it |
| V5 | File handling | accepts, creates or serves files | Types, sizes, scan for malware |
| V6 | Authentication | lets people or services sign in, itself or through a provider | Second factor; password rules; account recovery |
| V7 | Session management | remembers who is signed in | How long; sign out everywhere |
| V8 | Authorization | has data or actions that not everybody may use | Roles, and who owns which data |
| V9 | Self-contained tokens | creates or accepts JWTs or similar signed tokens | How a token is revoked |
| V10 | OAuth and OIDC | signs people in with a provider, or is a provider | Which provider and scopes |
| V11 | Cryptography | hashes passwords, encrypts, signs, or makes random tokens | Who holds the keys; how they change |
| V12 | Secure communication | talks over a network | – |
| V13 | Configuration | has secrets, or services behind it such as a database | Where secrets live |
| V14 | Data protection | keeps data that is not public | Retention, deletion, backups |
| V15 | Secure coding and architecture | uses third-party packages, so nearly always | How fast updates must be made |
| V16 | Security logging and error handling | runs as a service, so nearly always | What is logged, for how long, who reads it |
| V17 | WebRTC | has audio or video in real time, or peer connections | – |

Typical mistakes:

- V3 is marked "no" for an API that sets a session cookie. The cookie rules are in V3.
- V9 is marked "no" although the sign-in provider sends a signed token that the API accepts.
- V13 is forgotten for the connection between the API and its database.
- V14 covers logs and backups too, not only the database.
