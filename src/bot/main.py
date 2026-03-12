import logging
import json
from pathlib import Path
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from .config import get_config
from .security import (
    is_allowed_user, sanitize_relative_path, resolve_within_workspace,
    safe_truncate, validate_exe_exists
)
from .picoclaw_runner import run_picoclaw
from .llm import query_ollama
from .state import user_state

logger = logging.getLogger(__name__)

def check_picoclaw_config():
    cfg = get_config()
    config_path = Path.home() / ".picoclaw" / "config.json"
    if not config_path.exists():
        logger.warning("PicoClaw config not found. Please run 'picoclaw.exe onboard'")
        return

    try:
        with open(config_path, 'r') as f:
            data = json.load(f)

        defaults = data.get('agents', {}).get('defaults', {})
        workspace = defaults.get('workspace')
        restrict = defaults.get('restrict_to_workspace')

        if workspace != str(cfg.picoclaw_workspace_dir):
            logger.warning(f"PicoClaw workspace mismatch: expected {cfg.picoclaw_workspace_dir}, got {workspace}")

        if restrict != True:
            logger.warning("PicoClaw restrict_to_workspace should be true")

    except Exception as e:
        logger.warning(f"Error reading PicoClaw config: {e}")

    # SECURITY: Validate that exe exists
    try:
        validate_exe_exists(cfg.picoclaw_exe_path)
    except ValueError as e:
        logger.error(f"SECURITY: {e}")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return
    await update.message.reply_text("ClawBot ready. Use /clawhelp for commands.")

async def claw_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /claw [--dir <subdir>] <prompt>")
        return

    # Parse optional --dir parameter
    args = context.args
    target_dir = None
    
    if args[0] == "--dir" and len(args) > 1:
        target_dir = args[1]
        prompt = ' '.join(args[2:])
    else:
        prompt = ' '.join(args)
    
    if not prompt:
        await update.message.reply_text("Usage: /claw [--dir <subdir>] <prompt>")
        return
    
    user_id = update.effective_user.id
    cfg = get_config()
    
    # Determine which directory to use
    if target_dir:
        # Use provided directory
        try:
            # SECURITY: Sanitize and validate the target directory path
            rel_path = sanitize_relative_path(target_dir)
            cwd_for_picoclaw = resolve_within_workspace(cfg.picoclaw_workspace_dir, rel_path)
        except ValueError as e:
            await update.message.reply_text(f"Error: Invalid directory path - {str(e)[:100]}")
            logger.warning(f"SECURITY: User {user_id} attempted invalid directory: {e}")
            return
    else:
        # Use current directory from user state
        current_dir = user_state.get_current_dir(user_id)
        try:
            cwd_for_picoclaw = resolve_within_workspace(cfg.picoclaw_workspace_dir, current_dir)
        except ValueError as e:
            await update.message.reply_text(f"Error: Invalid workspace path")
            logger.warning(f"SECURITY: User {user_id} attempted invalid workspace access: {e}")
            return
    
    # Use Ollama if enabled, otherwise fall back to PicoClaw
    if cfg.use_ollama:
        await update.message.reply_text("Querying Ollama...")
        response = await query_ollama(
            prompt,
            model=cfg.ollama_model,
            host=cfg.ollama_host,
            timeout_s=cfg.ollama_timeout_seconds
        )
    else:
        wrapper = f"You are a coding agent operating inside the workspace directory: {cwd_for_picoclaw}. You may create/edit files only inside this workspace. Prefer creating files rather than pasting huge code blocks. After changes, briefly summarize what files were created/modified."
        full_prompt = f"{wrapper}\n\n{prompt}"

        await update.message.reply_text("Running PicoClaw...")

        result = await run_picoclaw(full_prompt, cwd_for_picoclaw, cfg.picoclaw_exe_path, cfg.picoclaw_timeout_seconds)

        response = ""
        if result.stderr:
            response += f"Error:\n{result.stderr}\n\n"
        response += f"Output:\n{result.stdout}"

    response = safe_truncate(response, cfg.max_telegram_message_chars)
    await update.message.reply_text(response)

async def clawcd_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /clawcd <relative_subdir>")
        return

    rel_path_str = ' '.join(context.args)
    user_id = update.effective_user.id
    cfg = get_config()
    
    try:
        # SECURITY: Sanitize and validate the subdirectory path
        rel_path = sanitize_relative_path(rel_path_str)
        validated_path = resolve_within_workspace(cfg.picoclaw_workspace_dir, rel_path)
        
        # SECURITY: Set user's current directory to the validated path
        user_state.set_current_dir(user_id, rel_path)
        await update.message.reply_text(f"Changed to {rel_path}")
    except ValueError as e:
        await update.message.reply_text(f"Error: {str(e)[:100]}")
        logger.warning(f"SECURITY: User {user_id} attempted invalid directory: {e}")

async def clawls_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return

    user_id = update.effective_user.id
    current_dir = user_state.get_current_dir(user_id)
    cfg = get_config()
    
    # SECURITY: Validate workspace access
    try:
        cwd = resolve_within_workspace(cfg.picoclaw_workspace_dir, current_dir)
    except ValueError as e:
        await update.message.reply_text(f"Error: Invalid workspace path")
        logger.warning(f"SECURITY: User {user_id} attempted invalid workspace access in clawls: {e}")
        return

    try:
        # Ensure directory exists; if not, create it
        cwd.mkdir(parents=True, exist_ok=True)
        files = list(cwd.iterdir())
        file_list = [f.name for f in files[:20]]  # Limit to 20
        if len(files) > 20:
            file_list.append("... (truncated)")
        response = "\n".join(file_list) if file_list else "(empty)"
        await update.message.reply_text(safe_truncate(response, cfg.max_telegram_message_chars))
    except PermissionError:
        await update.message.reply_text("Error: Permission denied")
        logger.warning(f"SECURITY: User {user_id} lacked read permissions in {cwd}")
    except Exception as e:
        await update.message.reply_text(f"Error reading directory: {str(e)[:100]}")
        logger.error(f"Error listing directory {cwd}: {e}")

async def clawcat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /clawcat <relative_file>")
        return

    rel_file_str = ' '.join(context.args)
    user_id = update.effective_user.id
    cfg = get_config()
    
    try:
        # SECURITY: Sanitize relative file path first
        rel_file = sanitize_relative_path(rel_file_str)
        
        # SECURITY: Get validated workspace directory
        current_dir = user_state.get_current_dir(user_id)
        cwd = resolve_within_workspace(cfg.picoclaw_workspace_dir, current_dir)
        
        # SECURITY: Resolve the full file path within validated workspace
        full_path = resolve_within_workspace(cwd, rel_file)

        if not full_path.is_file():
            await update.message.reply_text("File not found or is a directory")
            return

        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()

        response = safe_truncate(content, cfg.max_telegram_message_chars)
        await update.message.reply_text(response)
    except ValueError as e:
        await update.message.reply_text(f"Error: {str(e)[:100]}")
        logger.warning(f"SECURITY: User {user_id} failed path validation in clawcat: {e}")
    except PermissionError:
        await update.message.reply_text("Error: Permission denied")
        logger.warning(f"SECURITY: User {user_id} lacked read permissions for file")
    except Exception as e:
        await update.message.reply_text(f"Error reading file: {str(e)[:100]}")
        logger.error(f"Error reading file: {e}")

async def clawhelp_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed_user(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return

    help_text = """
ClawBot Commands:
/claw <prompt> - Run PicoClaw with prompt in current directory
/claw --dir <subdir> <prompt> - Run PicoClaw in specified subdirectory
/clawcd <subdir> - Change to subdirectory (relative to workspace)
/clawls - List files in current directory
/clawcat <file> - Show file content
/clawhelp - Show this help

Examples:
/claw write a hello world script
/claw --dir src/utils create a helper function for parsing JSON

Safety: All operations are restricted to the configured workspace.
"""
    await update.message.reply_text(help_text)

def main():
    cfg = get_config()
    check_picoclaw_config()

    # Ensure workspace exists
    cfg.picoclaw_workspace_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(level=getattr(logging, cfg.log_level))

    application = Application.builder().token(cfg.telegram_bot_token).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("claw", claw_command))
    application.add_handler(CommandHandler("clawcd", clawcd_command))
    application.add_handler(CommandHandler("clawls", clawls_command))
    application.add_handler(CommandHandler("clawcat", clawcat_command))
    application.add_handler(CommandHandler("clawhelp", clawhelp_command))

    logger.info("Bot starting...")
    application.run_polling()

if __name__ == "__main__":
    main()