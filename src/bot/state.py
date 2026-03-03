from pathlib import Path
from typing import Dict
from .config import get_config

class UserState:
    def __init__(self):
        self.current_dirs: Dict[int, Path] = {}

    def get_current_dir(self, user_id: int) -> Path:
        cfg = get_config()
        return self.current_dirs.get(user_id, Path(cfg.default_project_subdir))

    def set_current_dir(self, user_id: int, rel_path: Path):
        # Sanitize the provided relative path and ensure it stays inside the
        # configured workspace.
        from .security import sanitize_relative_path, resolve_within_workspace

        # `rel_path` may already be a Path; convert to str for sanitization
        safe_rel = sanitize_relative_path(str(rel_path))
        cfg = get_config()
        # resolve the directory inside the workspace (also follows symlinks)
        target = resolve_within_workspace(cfg.picoclaw_workspace_dir, safe_rel)
        target.mkdir(parents=True, exist_ok=True)
        self.current_dirs[user_id] = Path(safe_rel)

# Global state
user_state = UserState()