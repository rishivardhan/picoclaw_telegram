import asyncio
import logging
from typing import Optional
import ollama

logger = logging.getLogger(__name__)


async def query_ollama(
    prompt: str,
    model: str = "llama2",
    host: str = "http://localhost:11434",
    timeout_s: int = 120
) -> str:
    """
    Query Ollama for a response to the given prompt.
    
    Args:
        prompt: The input prompt
        model: The Ollama model to use (default: "llama2")
        host: The Ollama server host URL (default: "http://localhost:11434")
        timeout_s: Timeout in seconds for the request
    
    Returns:
        The model's response text
    """
    logger.info(f"Querying Ollama model '{model}' at {host}")
    
    try:
        # Create Ollama client with the specified host
        client = ollama.Client(host=host)
        
        # Run the Ollama request in a thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        response = await asyncio.wait_for(
            loop.run_in_executor(
                None,
                lambda: client.generate(
                    model=model,
                    prompt=prompt,
                    stream=False
                )
            ),
            timeout=timeout_s
        )
        
        # Extract the response text
        if isinstance(response, dict) and 'response' in response:
            return response['response'].strip()
        else:
            return str(response).strip()
    
    except asyncio.TimeoutError:
        logger.error(f"Ollama request timed out after {timeout_s} seconds")
        return "(timeout - Ollama took too long to respond)"
    except ConnectionError as e:
        logger.error(f"Failed to connect to Ollama at {host}: {e}")
        return f"(connection error - is Ollama running at {host}?)"
    except Exception as e:
        logger.error(f"Error querying Ollama: {e}")
        return f"(error - {str(e)[:100]})"
