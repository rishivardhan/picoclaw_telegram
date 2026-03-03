import os
from pathlib import Path
from src.bot.config import Config

def test_config_parsing():
    # Mock env vars
    env_vars = {
        "TELEGRAM_BOT_TOKEN": "test_token",
        # environment variables containing complex types must be valid JSON
        "ALLOWED_USER_IDS": "[123, 456]",
        "PICOCLAW_WORKSPACE_DIR": "/tmp/workspace",
        "PICOCLAW_TIMEOUT_SECONDS": "60",
        "LOG_LEVEL": "DEBUG",
        "MAX_TELEGRAM_MESSAGE_CHARS": "2000",
        "DEFAULT_PROJECT_SUBDIR": "project",
        "USE_OLLAMA": "false",
        "OLLAMA_HOST": "http://localhost:11434",
        "OLLAMA_MODEL": "qwen2.5",
        "OLLAMA_TIMEOUT_SECONDS": "30"
    }

    for k, v in env_vars.items():
        os.environ[k] = v

    config = Config()
    assert config.telegram_bot_token == "test_token"
    assert config.allowed_user_ids == [123, 456]
    assert config.picoclaw_workspace_dir == Path("/tmp/workspace")
    assert config.picoclaw_timeout_seconds == 60
    assert config.log_level == "DEBUG"
    assert config.max_telegram_message_chars == 2000
    assert config.default_project_subdir == "project"
    # Ollama settings should be parsed correctly
    assert config.use_ollama is False
    # allow trailing slash normalisation
    assert str(config.ollama_host).rstrip('/') == "http://localhost:11434"
    assert config.ollama_model == "qwen2.5"
    assert config.ollama_timeout_seconds == 30