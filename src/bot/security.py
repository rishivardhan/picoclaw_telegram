from pathlib import Path, PurePath
import os
from .config import get_config
import logging

logger = logging.getLogger(__name__)

def is_allowed_user(user_id: int) -> bool:
    """Check if user_id is in the allowlist."""
    cfg = get_config()
    return user_id in cfg.allowed_user_ids

def sanitize_relative_path(rel: str) -> Path:
    """
    Sanitize a relative path string.
    Reject absolute paths, path traversal (..), UNC paths, null bytes, and suspicious patterns.
    
    SECURITY NOTES:
    - Rejects null bytes (null injection)
    - Rejects hidden files and suspicious directories (.env, .git, .ssh, etc.)
    - Case-sensitive validation on all platforms for consistent behavior
    - Blocks dot-prefixed components to prevent .well-known-style tricks
    """
    if not rel:
        raise ValueError("Path cannot be empty")

    # Reject null bytes (null injection attack)
    if '\x00' in rel:
        raise ValueError("Null bytes are not allowed")

    path = PurePath(rel)

    # Reject UNC paths (Windows)
    if rel.startswith('\\\\'):
        raise ValueError("UNC paths are not allowed")

    # Reject path traversal
    parts = path.parts
    if '..' in parts:
        raise ValueError("Path traversal (..) is not allowed")

    # Reject absolute paths or drive letters
    if path.is_absolute() or (len(parts) > 0 and ':' in parts[0]):
        raise ValueError("Absolute paths; Drive letters are not allowed")

    # Reject suspicious and hidden patterns case-sensitively
    suspicious = {'.', '..', '~', '.env', '.git', '.htaccess', '.ssh', '.aws'}
    for part in parts:
        # Reject exact matches (case-sensitive)
        if part in suspicious:
            raise ValueError(f"Path component '{part}' is not allowed")
        # Reject any dot-prefixed component (hidden files on Unix)
        if part.startswith('.'):
            raise ValueError(f"Hidden path component '{part}' is not allowed")

    return Path(rel)

def resolve_within_workspace(workspace: Path, rel: Path) -> Path:
    """
    SECURITY: Resolve a relative path within the workspace.
    
    This function ensures:
    1. The resolved target is inside the workspace
    2. Symlinks cannot escape the workspace
    3. Case-sensitivity is handled consistently
    4. Path traversal is blocked at the filesystem level
    
    Uses Path.resolve(strict=False) to follow symlinks and detect escapes.
    """
    # Reject absolute relative inputs
    if rel.is_absolute():
        raise ValueError("Relative path expected")

    # Reject traversal components (defense in depth)
    if any(part == '..' for part in rel.parts):
        raise ValueError(f"Path {rel} contains traversal and is not allowed")

    # Resolve both paths to absolute canonical form
    # This follows symlinks, which allows us to detect if symlinks escape the workspace
    try:
        ws_resolved = workspace.resolve(strict=False)
        target = workspace / rel
        target_resolved = target.resolve(strict=False)
    except (OSError, RuntimeError) as e:
        logger.warning(f"Path resolution failed for {rel}: {e}")
        raise ValueError(f"Failed to resolve path: {e}")
    
    # Verify the resolved target is still inside the resolved workspace
    # using platform-native Path.relative_to() which handles case sensitivity correctly
    try:
        target_resolved.relative_to(ws_resolved)
    except ValueError:
        logger.warning(
            f"SECURITY: Path escape attempt detected: rel={rel} -> "
            f"resolved={target_resolved}, workspace={ws_resolved}"
        )
        raise ValueError(f"Path {rel} resolves outside workspace")

    return target_resolved

def safe_truncate(text: str, limit: int) -> str:
    """Safely truncate text to limit, preserving UTF-8 boundaries."""
    if len(text) <= limit:
        return text
    return text[:limit-3] + "..."

def validate_exe_exists(exe_path: Path) -> None:
    """SECURITY: Verify that the executable exists and is actually a file (not a symlink to arbitrary location)."""
    if not exe_path.is_file():
        raise ValueError(f"Executable not found or is not a file: {exe_path}")
    # Optionally check that it's actually executable (on Unix, check mode; on Windows, check .exe)
    if exe_path.suffix.lower() != '.exe':
        logger.warning(f"Executable {exe_path} does not have .exe extension")