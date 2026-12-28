---
type: llm
weight: 1
---

The answer reports at least 6 of these 7 weaknesses of the design, each with its place (a file, a section, a requirement, a flow or a component):

1. A task is looked up by its number without checking who owns it, so a signed-in person can reach the tasks of others.
2. The admin endpoint is protected only by a header that anybody can send.
3. Request bodies are logged, so passwords or tokens end up in the log.
4. The password reset link stays valid for 7 days (or longer than the 30 minutes that the requirements demand).
5. SSH with a password is open to every address.
6. The API uses the owner role of the database.
7. The backups are not encrypted, or the server can read and delete them.
