#!/usr/bin/env python3
"""Test script to verify Ollama integration with clawbot"""
import os
import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.bot.config import get_config, clear_config_cache
from src.bot.llm import query_ollama


import pytest

@pytest.mark.asyncio
async def test_ollama_integration():
    """Test the Ollama integration"""
    print("=" * 60)
    print("Testing Ollama Integration with ClawBot")
    print("=" * 60)
    
    # ensure necessary env vars are present for config
    # override env values explicitly to avoid leakage from user .env
    os.environ['TELEGRAM_BOT_TOKEN'] = 'dummy'
    os.environ['ALLOWED_USER_IDS'] = '[123]'
    os.environ['PICOCLAW_WORKSPACE_DIR'] = '/tmp/workspace'
    os.environ['PICOCLAW_TIMEOUT_SECONDS'] = '60'
    os.environ['LOG_LEVEL'] = 'INFO'
    os.environ['MAX_TELEGRAM_MESSAGE_CHARS'] = '3500'
    os.environ['DEFAULT_PROJECT_SUBDIR'] = '.'
    os.environ['USE_OLLAMA'] = 'true'
    os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
    os.environ['OLLAMA_MODEL'] = 'qwen2.5'
    os.environ['OLLAMA_TIMEOUT_SECONDS'] = '30'

    # Clear cache to reload config
    clear_config_cache()
    cfg = get_config()
    
    print(f"\n✓ Config loaded successfully")
    print(f"  - USE_OLLAMA: {cfg.use_ollama}")
    print(f"  - OLLAMA_HOST: {cfg.ollama_host}")
    print(f"  - OLLAMA_MODEL: {cfg.ollama_model}")
    print(f"  - OLLAMA_TIMEOUT: {cfg.ollama_timeout_seconds}s")
    
    if not cfg.use_ollama:
        print("\n⚠ Ollama is disabled in config (USE_OLLAMA=false)")
        print("  Set USE_OLLAMA=true in .env to enable")
        return False
    
    print(f"\n📡 Testing connection to Ollama at {cfg.ollama_host}...")
    print(f"   Using model: {cfg.ollama_model}")
    
    # Test with a simple prompt
    test_prompt = "Say 'Hello from Ollama' and nothing else"
    
    print(f"\n📝 Sending test prompt: '{test_prompt}'")
    response = await query_ollama(
        test_prompt,
        model=cfg.ollama_model,
        host=cfg.ollama_host,
        timeout_s=cfg.ollama_timeout_seconds
    )
    
    print(f"\n✓ Response received:")
    print(f"  {response}")
    
    # Check if response contains error indicators
    if "error" in response.lower() or "timeout" in response.lower() or "connection" in response.lower():
        print("\n❌ Connection Error Detected!")
        print("  Make sure Ollama is running: ollama serve")
        return False
    
    print("\n" + "=" * 60)
    print("✅ Ollama Integration Test PASSED!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    print("\nStarting Ollama integration test...\n")
    success = asyncio.run(test_ollama_integration())
    sys.exit(0 if success else 1)
