# ClawBot

A Telegram bot for interacting with PicoClaw or Ollama AI models within a restricted workspace.

## Security

**IMPORTANT**: Before running, review [SECURITY.md](SECURITY.md) for:
- Configuration security best practices
- Path traversal & symlink protections
- File access restrictions
- Deployment security checklist

## Installation

1. Clone this repository.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in the required values:
   ```
   cp .env.example .env
   ```
4. Edit `.env` with your settings.

## Configuration

All configuration values are managed centrally via the `Config` class
(`src/bot/config.py`).  The bot reads **only** from environment variables and a
single `.env` file that lives at the project root.  There is no ad-hoc access to
`os.environ` elsewhere in the codebase, which prevents accidental leakage of
secrets and makes auditing straightforward.

### Required Environment Variables

- `TELEGRAM_BOT_TOKEN`: Your Telegram bot token from @BotFather
- `ALLOWED_USER_IDS`: JSON list of allowed Telegram user IDs (e.g., `[123,456]`)
- `PICOCLAW_EXE_PATH`: Path to picoclaw.exe (default: C:\Users\rishi\picoclaw\picoclaw.exe)
- `PICOCLAW_WORKSPACE_DIR`: Absolute path to the workspace directory
- `PICOCLAW_TIMEOUT_SECONDS`: Timeout for PicoClaw operations (default: 120)
- `LOG_LEVEL`: Logging level (default: INFO)

### Optional Environment Variables

- `MAX_TELEGRAM_MESSAGE_CHARS`: Max characters in Telegram messages (default: 3500)
- `DEFAULT_PROJECT_SUBDIR`: Default subdirectory within workspace (default: .)
- `USE_OLLAMA`: Use Ollama instead of PicoClaw for responses (default: true)
- `Ollama Setup

1. Install Ollama from [ollama.ai](https://ollama.ai)
2. Start the Ollama server:
   ```
   ollama serve
   ```
3. In another terminal, pull a model:
   ```
   ollama pull llama2
   ```
   (or try `mistral`, `neural-chat`, `dolphin-mixtral`, etc.)
4. Set `USE_OLLAMA=true` in your `.env` file

## PicoClaw Setup (Alternative)

If you want to use PicoClaw instead of Ollama:
1. Set `USE_OLLAMA=false` in your `.env` file
2. Ensure PicoClaw is installed and onboarded:
   ```
   .\picoclaw.exe onboard
   ```
3. Ensure PicoClaw is installed and onboarded:
   ```
   .\picoclaw.exe onboard
   ```
2. Verify the config at `C:\Users\<user>\.picoclaw\config.json` has:
   - `agents.defaults.workspace` set to your `PICOCLAW_WORKSPACE_DIR`
   - `agents.defaults.restrict_to_workspace` set to `true`

## Running the Bot

```
python -m src.bot.main
```

## Commands

- `/claw <prompt>`: Run PicoClaw with the given prompt in the current directory
- `/clawcd <subdir>`: Change to a subdirectory within the workspace
- `/clawls`: List files in the current directory
- `/clawcat <file>`: Show the content of a file
- `/clawhelp`: Show help

## Safety

- Only allowlisted users can use the bot
- All file operations are restricted to the configured workspace
- PicoClaw operations have timeouts
- Path traversal and absolute paths are blocked

## Getting Your Telegram User ID

1. Message @userinfobot on Telegram
2. It will reply with your user ID
3. Add it to `ALLOWED_USER_IDS` in `.env`