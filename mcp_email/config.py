from typing import Annotated
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_csv(v):
    return [t.strip() for t in v.split(",") if t.strip()] if isinstance(v, str) else v


class MailArchiveServerConfig(BaseModel):
    """mail-archive-server — the sole holder of mail credentials; Gateway
    holds none (handoff spec §0's decisions, superseding §8.1's original
    per-account IMAPConfig design). `accounts` is an ergonomic filter only
    (empty = every account the bearer token can see) — never a security
    control, the token's own server-side scope is that."""
    base_url: str = ""
    bearer_token: str = ""
    accounts: Annotated[list[str], NoDecode] = []

    @field_validator("accounts", mode="before")
    @classmethod
    def _split_accounts(cls, v):
        return _split_csv(v)


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 4201
    # Each entry is `label:secret` or a bare secret (see mcp_email.auth.parse_clients).
    auth_tokens: Annotated[list[str], NoDecode] = []

    @field_validator("auth_tokens", mode="before")
    @classmethod
    def _split_tokens(cls, v):
        return _split_csv(v)


class UsageLogConfig(BaseModel):
    """Per-request `/mcp` usage logging. Always writes to stdout (lines prefixed
    `usage `); also appends pure JSONL to `path` when set, rotating it. The
    deployment sets the path in the container env; locally, unset means
    stdout-only (gateway's own default, and it keeps a bare local run from
    trying to write /var/log)."""
    enabled: bool = True
    path: str = ""
    max_bytes: int = 10_485_760
    backups: int = 5


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_EMAIL_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    mail_archive_server: MailArchiveServerConfig = MailArchiveServerConfig()
    server: ServerConfig = ServerConfig()
    usage_log: UsageLogConfig = UsageLogConfig()
