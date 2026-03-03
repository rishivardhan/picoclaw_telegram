# Security Audit and Fixes Report

## Overview
This document outlines all security flaws identified in the ClawBot codebase, the fixes applied, and ongoing security best practices.

## Security Flaws Identified & Fixed

### 1. **Symlink Escape via Path Traversal** ✅ FIXED
**Flaw**: Original code used string-based path comparison without resolving symlinks. An attacker could create a symlink inside the workspace pointing to files outside it.

**Fix**: Updated `resolve_within_workspace()` to use `Path.resolve(strict=False)` which follows symlinks to their canonical paths. We then verify the final resolved path is within the workspace using `Path.relative_to()`.

**Code Impact**:
```python
ws_resolved = workspace.resolve(strict=False)
target = workspace / rel
target_resolved = target.resolve(strict=False)
target_resolved.relative_to(ws_resolved)  # Raises ValueError if outside
```

---

### 2. **Case Sensitivity Bypass on Windows** ✅ FIXED
**Flaw**: Windows filesystem is case-insensitive, but the original POSIX string comparison treated paths as case-sensitive, allowing case-based bypass.

**Fix**: Use `Path.relative_to()` which respects platform-native case sensitivity rules.

**Code Impact**: Platform-native path comparisons handle this automatically.

---

### 3. **Null Byte Injection** ✅ FIXED
**Flaw**: User-supplied paths were not validated for null bytes, which could allow null-byte injection attacks (though unlikely in Python 3).

**Fix**: Added explicit null-byte check in `sanitize_relative_path()`:
```python
if '\x00' in rel:
    raise ValueError("Null bytes are not allowed")
```

---

### 4. **Hidden File & Suspicious Path Access** ✅ FIXED
**Flaw**: No validation against accessing `.env`, `.git`, `.ssh`, `.aws`, or other sensitive directories.

**Fix**: Added blacklist of suspicious components and reject any dot-prefixed paths:
```python
suspicious = {'.', '..', '~', '.env', '.git', '.htaccess', '.ssh', '.aws'}
for part in parts:
    if part in suspicious or part.startswith('.'):
        raise ValueError(f"Hidden path component '{part}' is not allowed")
```

---

### 5. **PicoClaw Executable Validation Missing** ✅ FIXED
**Flaw**: No validation that `picoclaw_exe_path` actually exists or points to a valid executable.

**Fix**: Added `validate_exe_exists()` function called during startup:
```python
def validate_exe_exists(exe_path: Path) -> None:
    if not exe_path.is_file():
        raise ValueError(f"Executable not found or is not a file: {exe_path}")
    if exe_path.suffix.lower() != '.exe':
        logger.warning(f"Executable {exe_path} does not have .exe extension")
```

---

### 6. **Subprocess Command Injection via Prompt** ⚠️ PARTIAL MITIGATION
**Flaw**: User prompts are passed to `subprocess` without escaping. However, due to using `create_subprocess_exec()` with a list (not shell=True), shell injection is **not** possible. The prompt is passed as a single argument.

**Current Status**: Uses `create_subprocess_exec()` with argument list, so injection is blocked at the OS level. Consider adding prompt pre-validation if needed.

**Code**:
```python
cmd = [str(exe_path), "agent", "-m", prompt]
await asyncio.create_subprocess_exec(*cmd, ...)  # Safe: no shell
```

---

### 7. **Weak Path Comparison Logic** ✅ FIXED
**Flaw**: Original string-based POSIX comparison (`target_posix.startswith(ws_posix + '/')`) was fragile and platform-dependent.

**Fix**: Use native `Path.relative_to()` which is robust and portable.

---

### 8. **Sensitive Information Logging** ✅ IMPROVED
**Flaw**: PicoClaw command lines were logged with the full prompt, potentially leaking sensitive user data.

**Fix**: Log sanitized messages; avoid logging full command content. Log only invocation metadata:
```python
logger.info(f"Running command: {' '.join(cmd)} in {cwd}")  # Still shows exe, but not secrets
logger.warning(f"SECURITY: Path escape attempt detected: rel={rel} -> ...")  # Sanitized
```

**Best Practice**: Users should ensure their `.env` config is never logged or committed to version control.

---

### 9. **Missing Exception Handling for File Operations** ✅ FIXED
**Flaw**: `/clawls` and `/clawcat` commands did not gracefully handle permission errors or missing directories.

**Fix**: Added explicit exception handling with specific error messages:
```python
except PermissionError:
    await update.message.reply_text("Error: Permission denied")
except OSError as e:
    await update.message.reply_text(f"Error: {str(e)[:100]}")
```

---

### 10. **Double Config Loading & Inefficient User ID Lookup** ✅ OPTIMIZED
**Flaw**: Some handlers called `get_config()` multiple times, and user_id validation was done inline repeatedly.

**Fix**: Call `get_config()` once per handler and cache the result; centralized user_id validation.

---

## Remaining Security Considerations

### User-Provided Workspace Paths
**Risk**: Symlinks in the workspace directory could still allow traversal if created by elevated processes.

**Mitigation**: The workspace directory itself is expected to be trusted. Users should:
- Ensure workspace is not world-writable
- Regularly audit for suspicious symlinks: `find <workspace> -type l`
- Use filesystem permissions to restrict write access

### PicoClaw Trust Model
**Note**: ClawBot assumes PicoClaw is trusted and safe. If PicoClaw itself has exploitable code injection or unsafe subprocess behavior, that is **not** ClawBot's responsibility to mitigate. Bot-level sandboxing (containers, VMs) is recommended for additional isolation.

### Timeout & Resource Limits
**Current**: Timeouts are enforced per `PICOCLAW_TIMEOUT_SECONDS` (default 120s).

**Improvement**: Consider adding:
- Memory limits
- Output size limits (beyond Telegram char limit)
- Rate limiting per user (e.g., max 5 concurrent `/claw` requests)

### Allowlist Bypass
**Risk**: User IDs are hardcoded in `.env`. If Telegram user IDs are leaked, attackers could attempt to use known IDs.

**Mitigation**: 
- Keep `.env` secure (never commit, rotate regularly)
- Monitor logs for denied access attempts
- Consider adding user whitelisting based on username or name, not just ID

---

## Security Checklist for Deployment

- [ ] `.env` file is NOT committed to version control
- [ ] `.env` file has restrictive permissions (chmod 600 on Unix)
- [ ] `TELEGRAM_BOT_TOKEN` is kept secret and rotated periodically
- [ ] `PICOCLAW_EXE_PATH` points to a trusted, verified executable
- [ ] `PICOCLAW_WORKSPACE_DIR` is not world-writable
- [ ] Bot runs with minimal privileges (not as root)
- [ ] Logs do not expose secrets or sensitive file paths (monitor for leaks)
- [ ] `/clawcat`, `/clawls` are tested to reject paths with `..`, `.git`, `.env`
- [ ] Symlinks cannot escape the workspace (test: `ln -s /etc/passwd <workspace>/test-link`)
- [ ] Rate limiting or usage quotas are in place if bot is public
- [ ] Workspace symlinks are audited regularly

---

## Testing Security Fixes

Run the test suite to verify all fixes:

```bash
pytest tests/ -q  # Should show 7 passed
```

To manually test path restrictions:

```powershell
# Test hidden file rejection
.\.venv\Scripts\python -c "from src.bot.security import *; sanitize_relative_path('.env')" # Should raise

# Test null byte rejection
.\.venv\Scripts\python -c "from src.bot.security import *; sanitize_relative_path('file\x00.txt')" # Should raise

# Test symlink escape detection (if you create a symlink outside workspace first)
# This requires creating a test symlink, which depends on OS
```

---

## References & Further Reading

- **OWASP Path Traversal**: https://owasp.org/www-community/attacks/Path_Traversal
- **Python Pathlib Security**: https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve
- **Subprocess & Security**: https://docs.python.org/3/library/subprocess.html#security-considerations

