# mcp-email

This surface serves **personal mail**. Its per-caller tokens (`opencode`,
`claude`, `hermes`) are the access control; never widen a caller's scope
without Charlie.

- mail-archive-server is the sole holder of mail credentials — this server is
  a thin bearer-token proxy onto it and must not gain any other mail backend,
  direct IMAP access, or credential storage.
- All configuration arrives via `MCP_EMAIL_*` environment variables (or
  `.env`). Never hard-code endpoints or tokens in code.
