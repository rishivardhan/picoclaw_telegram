import os
from pathlib import Path

from src.bot.state import UserState
from src.bot.config import config, clear_config_cache

# reset configuration for tests
import pytest

@pytest.fixture(autouse=True)
def reset_env(monkeypatch):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'dummy')
    monkeypatch.setenv('ALLOWED_USER_IDS', '[123]')
    monkeypatch.setenv('PICOCLAW_WORKSPACE_DIR', '/tmp/workspace')
    monkeypatch.setenv('PICOCLAW_TIMEOUT_SECONDS', '60')
    monkeypatch.setenv('LOG_LEVEL', 'INFO')
    monkeypatch.setenv('MAX_TELEGRAM_MESSAGE_CHARS', '3500')
    monkeypatch.setenv('DEFAULT_PROJECT_SUBDIR', '.')
    monkeypatch.setenv('USE_OLLAMA', 'false')
    monkeypatch.setenv('OLLAMA_HOST', 'http://localhost:11434')
    monkeypatch.setenv('OLLAMA_MODEL', 'qwen2.5')
    monkeypatch.setenv('OLLAMA_TIMEOUT_SECONDS', '30')
    clear_config_cache()
    yield
    clear_config_cache()

def test_user_state():
    state = UserState()
    user_id = 123

    # Default
    assert state.get_current_dir(user_id) == Path(config.default_project_subdir)

    # Set
    rel_path = Path("myproject")
    state.set_current_dir(user_id, rel_path)
    assert state.get_current_dir(user_id) == rel_path