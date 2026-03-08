import asyncio
import logging
from typing import Optional
import re
import ollama

logger = logging.getLogger(__name__)


def clean_ollama_response(response: str) -> str:
    """
    Clean up unnecessary details from Ollama response.
    Removes thinking blocks, metadata, and extra whitespace.
    
    Args:
        response: The raw response from Ollama
    
    Returns:
        Cleaned response text
    """
    if not response:
        return response
    
    # Remove thinking/reasoning blocks (common in some models)
    # Removes content between <think>...</think> or similar tags
    response = re.sub(r'<think>.*?</think>', '', response, flags=re.DOTALL | re.IGNORECASE)
    response = re.sub(r'\[thinking\].*?\[/thinking\]', '', response, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove metadata patterns like "Model: ...", "Generated in: ..."
    response = re.sub(r'^(Model|Generated|Duration|Tokens?):\s*.*$', '', response, flags=re.MULTILINE | re.IGNORECASE)
    
    # Remove common stats lines
    response = re.sub(r'^(Timing|Stats?|Metadata).*$', '', response, flags=re.MULTILINE | re.IGNORECASE)
    
    # Clean up extra whitespace while preserving intentional formatting
    lines = response.split('\n')
    lines = [line.rstrip() for line in lines]  # Remove trailing whitespace
    # Remove empty lines at the start and end, but preserve internal structure
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    response = '\n'.join(lines)
    
    # Remove multiple consecutive empty lines (reduce to single empty line)
    response = re.sub(r'\n\n\n+', '\n\n', response)
    
    return response.strip()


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
        # Ensure host is a string (in case it's an AnyUrl object)
        client = ollama.Client(host=str(host))
        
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
        # The ollama library returns a response object with multiple fields
        # We only want the actual text response, not the metadata
        response_text = None
        
        if isinstance(response, dict):
            # Handle dict response
            response_text = response.get('response', '')
        elif hasattr(response, 'response'):
            # Handle response object with response attribute
            response_text = response.response
        elif hasattr(response, '__dict__'):
            # Try to get response from object attributes
            response_text = getattr(response, 'response', str(response))
        else:
            response_text = str(response)
        
        if not response_text:
            response_text = str(response)
        
        response_text = response_text.strip()
        
        # Clean up unnecessary details before returning
        cleaned_response = clean_ollama_response(response_text)
        return cleaned_response
    
    except asyncio.TimeoutError:
        logger.error(f"Ollama request timed out after {timeout_s} seconds")
        return "(timeout - Ollama took too long to respond)"
    except ConnectionError as e:
        logger.error(f"Failed to connect to Ollama at {host}: {e}")
        return f"(connection error - is Ollama running at {host}?)"
    except Exception as e:
        logger.error(f"Error querying Ollama: {e}")
        return f"(error - {str(e)[:100]})"
