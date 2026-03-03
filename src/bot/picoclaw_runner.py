import asyncio
from pathlib import Path
from typing import NamedTuple
import logging

logger = logging.getLogger(__name__)

class Result(NamedTuple):
    stdout: str
    stderr: str
    returncode: int

async def run_picoclaw(prompt: str, cwd: Path, exe_path: Path, timeout_s: int) -> Result:
    """
    Run PicoClaw with the given prompt.
    """
    cmd = [str(exe_path), "agent", "-m", prompt]
    logger.info(f"Running command: {' '.join(cmd)} in {cwd}")

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            timeout=timeout_s
        )

        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout_s
        )

        stdout_str = stdout.decode('utf-8', errors='replace').strip()
        stderr_str = stderr.decode('utf-8', errors='replace').strip()

        if not stdout_str:
            stdout_str = "(no output)"

        return Result(stdout_str, stderr_str, process.returncode)

    except asyncio.TimeoutError:
        logger.error(f"PicoClaw timed out after {timeout_s} seconds")
        return Result("(timeout)", f"Process timed out after {timeout_s} seconds", -1)
    except Exception as e:
        logger.error(f"Error running PicoClaw: {e}")
        return Result("(error)", str(e), -1)