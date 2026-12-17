# mcp-email

Standalone MCP server with the email tools that split out of [Gateway](https://github.com/awfulwoman/gateway) (the gateway MCP split, [meta#75](https://github.com/awfulwoman/meta/issues/75)): searching mail, fetching bodies, marking messages read and listing accounts across every account the archive serves. This is the most sensitive personal-data surface in the split. 6 tools, served as a stateless streamable-HTTP MCP at `/mcp`, gated by per-caller bearer tokens.

## Tools (6 total)

| Tool | Description |
|---|---|
| `search_emails` | Full-text, sender, subject and date-range search over the archive (a periodically-synced copy, not live — it reports `stale_seconds`). |
| `list_emails` | Date-ordered listing with no query, same parameters. |
| `fetch_email_body` | Complete body of one email by its archive `id`. |
| `mark_email_read` | Marks a message read in the archive (upstream IMAP sync is still pending, reported as `upstream_synced: false`). |
| `fetch_unread_emails` | Syncs each configured account, then lists unseen mail across every account in scope. |
| `list_email_accounts` | Every mail account the bearer token can see, with message counts and sync health. |

## Running

```bash
# Install dependencies
uv sync

# HTTP mode (stateless MCP, default) — listens on the configured host/port
uv run mcp-email

# stdio mode (spawned on demand)
uv run mcp-email --transport stdio
```

### Docker

```bash
docker build -t mcp-email .
docker run -d --name mcp-email -p 4201:4201 --env-file .env \
  -e MCP_EMAIL_SERVER__HOST=0.0.0.0 mcp-email
```

The image runs as a non-root `app` user (uid 1000) and owns
`/var/log/mcp-email` for the usage log.

## Configuration

All config via environment variables (or `.env` file):

| Variable | Description |
|---|---|
| `MCP_EMAIL_MAIL_ARCHIVE_SERVER__BASE_URL` | mail-archive-server's URL — the only backend this server talks to. |
| `MCP_EMAIL_MAIL_ARCHIVE_SERVER__BEARER_TOKEN` | mail-archive-server bearer token. **The only mail credential in the system lives there, not here.** |
| `MCP_EMAIL_MAIL_ARCHIVE_SERVER__ACCOUNTS` | Comma-separated ergonomic account filter (empty = every account the token can see server-side). Not a security control — the token's own scope is that. |
| `MCP_EMAIL_SERVER__HOST` | HTTP server bind address (default 127.0.0.1). |
| `MCP_EMAIL_SERVER__PORT` | HTTP server port (default 4201). |
| `MCP_EMAIL_SERVER__AUTH_TOKENS` | Comma-separated bearer tokens required on `/mcp`. Each entry is `label:secret` (label names the caller in the usage log); a bare `secret` gets an auto label. Unset = auth disabled (startup warning). |
| `MCP_EMAIL_USAGE_LOG__ENABLED` | Log one JSON line per `/mcp` request (default `true`). |
| `MCP_EMAIL_USAGE_LOG__PATH` | Also append pure JSONL to this rotating file (default empty: stdout-only, like gateway; the deployment sets it to `/var/log/mcp-email/usage.jsonl`). |
| `MCP_EMAIL_USAGE_LOG__MAX_BYTES` / `__BACKUPS` | Rotation size and kept-file count (defaults 10 MiB, 5). |

## Auth model

Every `/mcp` request must carry `Authorization: Bearer <token>`. Callers are
identified per purpose with `label:secret` entries in
`MCP_EMAIL_SERVER__AUTH_TOKENS` — one token per agent (`opencode`, `claude`,
`hermes`), each its own secret field on 1Password's **App - MCP Email** item —
and the label, IP, tool and full arguments of every call are logged by the
usage middleware, so audit trails name the caller on this surface above all.

```json
{"ts":"2026-12-17T21:00:00.000000Z","caller":"opencode","ip":"172.17.0.1",
 "ua":"mcp/1.0","status":200,"duration_ms":9.3,
 "method":"tools/call","tool":"search_emails","args":{"query":"invoice","limit":5},"rpc_id":3}
```

## Boundary

mail-archive-server is the **sole holder of mail credentials** (IMAP logins of
every account, plus the token this server uses). mcp-email holds none: it is a
thin bearer-token proxy onto that archive's HTTP API, and it adds per-caller
tokens of its own on top. It exists to keep what can touch personal mail small,
named, and audited.
