import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field, AnyUrl
from pydantic import field_validator
from dotenv import load_dotenv

# Load .env early so BaseSettings can pick up values
load_dotenv()


class Config(BaseSettings):
    # --- required settings --------------------------------------------------
    telegram_bot_token: str = Field(...)
    allowed_user_ids: List[int] = Field(...)
    picoclaw_workspace_dir: Path = Field(...)

    # --- optional settings with safe defaults -------------------------------
    picoclaw_exe_path: Path = Field(default=Path("C:/Users/rishi/picoclaw/picoclaw.exe"))
    picoclaw_timeout_seconds: int = Field(default=120, ge=1)
    log_level: str = Field(default="INFO")
    max_telegram_message_chars: int = Field(default=3500, ge=1)
    default_project_subdir: str = Field(default=".")

    # Ollama settings
    use_ollama: bool = Field(default=True)
    ollama_host: AnyUrl = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama2")
    ollama_timeout_seconds: int = Field(default=120, ge=1)

    # pydantic v2 configuration
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    # ------------------------------------------------------------------------

    # --- Pydantic v2 style validators ---------------------------------------
    @field_validator('allowed_user_ids', mode='before')
    def parse_allowed_user_ids(cls, v):
        # handle comma-separated string or JSON list
        if isinstance(v, str):
            try:
                # try JSON first (used by pydantic-settings on env)
                import json
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [int(x) for x in parsed]
            except Exception:
                pass
            # fallback to simple comma split
            return [int(x.strip()) for x in v.split(',') if x.strip()]
        return v

    @field_validator('picoclaw_exe_path', 'picoclaw_workspace_dir', mode='before')
    def expand_path(cls, v):
        if isinstance(v, str):
            return Path(v).expanduser()
        return v

    @field_validator('log_level')
    def validate_log_level(cls, v):
        allowed = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v is None:
            return 'INFO'
        if v.upper() not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v.upper()

    @field_validator('picoclaw_workspace_dir')
    def validate_workspace_dir(cls, v: Path) -> Path:
        # Accept unix-style absolute paths (start with '/') or Windows absolute
        # paths (drive letter or UNC).  ``Path.is_absolute`` on Windows does not
        # treat leading slash as absolute, so we also check the string form.
        text = str(v)
        if not (v.is_absolute() or text.startswith(('/', '\\'))):
            raise ValueError("picoclaw_workspace_dir must be an absolute path")
        return v

    @field_validator('default_project_subdir')
    def validate_default_project_subdir(cls, v: str) -> str:
        from .security import sanitize_relative_path
        # reuse existing sanitization logic; will raise if invalid
        sanitize_relative_path(v)
        return v

    @field_validator('ollama_model')
    def validate_ollama_model(cls, v: str) -> str:
        if not v or '\n' in v or '\r' in v:
            # simple check to prevent injection/invalid strings
            raise ValueError('ollama_model must be a simple string')
        return v


# cached configuration instance; use get_config()/clear_config_cache()
CONFIG_CACHE: Config | None = None


def get_config() -> Config:
    """Return a singleton :class:`Config` instance.

    Configuration is read **only** from environment variables and the
    project-level ``.env`` file.  This centralization prevents accidental
    leakage of secrets or inconsistent values across the codebase.
    """
    global CONFIG_CACHE
    if CONFIG_CACHE is not None:
        return CONFIG_CACHE

    CONFIG_CACHE = Config()
    return CONFIG_CACHE


def clear_config_cache():
    """Clear the cached configuration (for tests).

    Ensures that a subsequent call to :func:`get_config` will re-read environment
    variables, allowing tests to modify ``os.environ`` between cases.
    """
    global CONFIG_CACHE
    CONFIG_CACHE = None


class _ConfigProxy:
    def __getattr__(self, item):
        return getattr(get_config(), item)


# Backwards-compatible `config` object that resolves attributes lazily.
config = _ConfigProxy()