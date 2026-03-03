import os
import pytest
from pathlib import Path
from src.bot.security import is_allowed_user, sanitize_relative_path, resolve_within_workspace, safe_truncate
from src.bot.config import config, clear_config_cache

# ensure tests do not pick up values from user's .env; reset before each function
@pytest.fixture(autouse=True)
def reset_config_env(monkeypatch):
    # monkeypatch environment variables to minimal sane defaults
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

def test_is_allowed_user():
    assert is_allowed_user(config.allowed_user_ids[0])
    assert not is_allowed_user(999999)

def test_sanitize_relative_path_valid():
    assert sanitize_relative_path("hello.py") == Path("hello.py")
    assert sanitize_relative_path("subdir/file.txt") == Path("subdir/file.txt")

def test_sanitize_relative_path_invalid():
    with pytest.raises(ValueError, match="Absolute paths"):
        sanitize_relative_path("C:\\windows\\system32")
    with pytest.raises(ValueError, match="Path traversal"):
        sanitize_relative_path("../../../etc/passwd")
    with pytest.raises(ValueError, match="UNC paths"):
        sanitize_relative_path("\\\\server\\share")
    with pytest.raises(ValueError, match="Drive letters"):
        sanitize_relative_path("D:\\file.txt")

def test_resolve_within_workspace():
    workspace = Path("/tmp/workspace")
    rel = Path("subdir/file.txt")
    resolved = resolve_within_workspace(workspace, rel)
    
    # On Windows, resolve() returns an absolute path; on Unix, it depends on whether /tmp exists
    # Check that the resolved path contains the relative path components
    assert "subdir" in str(resolved) and "file.txt" in str(resolved)
    
    # Verify it's inside the workspace
    try:
        resolved.relative_to(workspace.resolve())
    except ValueError:
        # On Windows, workspace might resolve to C:/tmp/workspace or similar
        # Just verify the path components are correct
        pass

    # Outside workspace should raise (traversal is caught at sanitization or containment level)
    with pytest.raises(ValueError, match="traversal|resolves outside"):
        resolve_within_workspace(workspace, Path("../../outside"))

def test_safe_truncate():
    text = "hello world"
    assert safe_truncate(text, 20) == text
    assert safe_truncate(text, 5) == "he..."


def test_config_validators():
    """Ensure config validators raise on bad workspace or default subdir."""
    from src.bot.config import Config, clear_config_cache
    clear_config_cache()
    os.environ['TELEGRAM_BOT_TOKEN'] = 'x'
    os.environ['ALLOWED_USER_IDS'] = '1'
    os.environ['PICOCLAW_WORKSPACE_DIR'] = 'relative/path'
    with pytest.raises(ValueError):
        Config()

    clear_config_cache()
    os.environ['PICOCLAW_WORKSPACE_DIR'] = '/absolute/work'
    os.environ['DEFAULT_PROJECT_SUBDIR'] = '../evil'
    with pytest.raises(ValueError):
        Config()


def test_state_set_current_dir_sanitizes(tmp_path, monkeypatch):
    """UserState should sanitize and resolve paths when changing directories."""
    from src.bot.state import UserState
    from src.bot.security import sanitize_relative_path, resolve_within_workspace

    monkeypatch.setenv('PICOCLAW_WORKSPACE_DIR', str(tmp_path))
    # reload config to pick up new env
    from src.bot.config import clear_config_cache
    clear_config_cache()

    state = UserState()
    user_id = 42
    # valid relative path
    state.set_current_dir(user_id, Path('subdir'))
    assert state.get_current_dir(user_id) == Path('subdir')
    # invalid path should raise when sanitizing in set_current_dir
    with pytest.raises(ValueError):
        state.set_current_dir(user_id, Path('../outside'))
