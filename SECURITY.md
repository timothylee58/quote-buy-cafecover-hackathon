# Security Policy

## Practices in this project

- **Secrets:** never committed. Use `.env` (git-ignored) and document variables in `.env.example`.
- **Input validation:** all API inputs are validated against a schema before use.
- **Data:** only synthetic or mock data is used. No real customer or personal data.
- **Dependencies:** a lock file is committed, Dependabot is enabled, and an audit runs in CI.
- **Errors:** API responses never expose stack traces or internal details.
- **CORS:** restricted to the known frontend origin.

## Reporting a vulnerability

This is a hackathon project. If you find an issue, open a GitHub issue labelled `security`, or contact the team at <team contact>.
