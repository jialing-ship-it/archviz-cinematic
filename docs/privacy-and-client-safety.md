# Privacy and client safety

Published: original code, schemas, configuration, documentation and synthetic examples.

Never published: keys, tokens, account identifiers, billing data or balances, private or signed URLs, local paths, client or project names, client renders and anything derived from them, internal correspondence, private records and their history.

## Practices
- Credentials stay in an operating-system keychain or environment variable, never in files, logs or records.
- The public repository starts with its own clean history; nothing is imported from the production folder's history.
- `.gitignore` excludes media, outputs and `.env`.
- `tests/test_publication_safety.py` fails on key-like strings, signed URLs, home-directory paths and email addresses. It is a guard, not a substitute for reading what you publish.
- If a secret is ever committed, revoke it; deleting it from the latest file is not enough.
