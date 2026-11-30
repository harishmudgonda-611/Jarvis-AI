# Security

Report security vulnerabilities privately to the repository owner rather than opening a public issue.

## Principles
- Never commit API keys, tokens, passwords, or private personal data.
- Keep provider secrets in backend environment variables.
- Treat automation as untrusted until a permission/confirmation layer is implemented.
- Do not enable financial trading, purchases, messaging, publishing, or destructive actions by default.
- Keep JARVIS bound to localhost for initial testing. Do not expose it to the public internet without authentication and TLS.
