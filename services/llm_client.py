"""
OpenAI LLM Client.

This module provides a client for interacting with OpenAI's GPT-4.1 model
for Source of Wealth extraction.

Features:
- Async and sync API support
- Automatic retry with exponential backoff
- Response parsing and validation
- Integration with caching service
- Structured output support
- Robust JSON repair for malformed responses
"""

import json
import logging
import re
from typing import Any, Optional, Type, TypeVar

from openai import OpenAI, APIError, RateLimitError, APITimeoutError
from pydantic import BaseModel
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from config import get_settings, SYSTEM_PROMPT
from services.cache_service import get_cache_service

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """
    Client for OpenAI GPT-4.1 API interactions.
    
    Provides methods for:
    - Chat completions with system/user prompts
    - JSON response parsing
    - Structured output with Pydantic models
    - Caching of responses
    
    Example:
        ```python
        client = LLMClient()
        response = client.chat("Extract SOW from this narrative...")
        ```
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: bool = True,
    ):
        """
        Initialize the LLM client.
        
        Args:
            api_key: OpenAI API key (defaults to settings)
            model: Model name (defaults to settings)
            temperature: Response temperature (defaults to settings)
            max_tokens: Max response tokens (defaults to settings)
            use_cache: Whether to use response caching
        """
        settings = get_settings()
        
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model
        self.temperature = temperature if temperature is not None else settings.openai_temperature
        self.max_tokens = max_tokens or settings.openai_max_tokens
        self.timeout = settings.openai_timeout
        self.use_cache = use_cache and settings.cache_enabled
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API key is required. Set OPENAI_API_KEY environment variable."
            )
        
        self.client = OpenAI(
            api_key=self.api_key,
            timeout=self.timeout,
        )
        
        self._cache = get_cache_service() if self.use_cache else None
        
        logger.info(
            f"LLMClient initialized with model={self.model}, "
            f"temperature={self.temperature}, cache={self.use_cache}"
        )
    
    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=60),
    )
    def chat(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: Optional[bool] = None,
        response_format: Optional[dict[str, str]] = None,
    ) -> str:
        """
        Send a chat completion request to GPT-4.1.
        
        Args:
            user_prompt: The user message/prompt
            system_prompt: System message (defaults to SYSTEM_PROMPT)
            temperature: Override temperature for this request
            max_tokens: Override max_tokens for this request
            use_cache: Override cache setting for this request
            response_format: Force response format (e.g., {"type": "json_object"})
            
        Returns:
            The assistant's response text
            
        Raises:
            APIError: If the API request fails
            ValueError: If response is empty
        """
        system = system_prompt or SYSTEM_PROMPT
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens or self.max_tokens
        cache_enabled = use_cache if use_cache is not None else self.use_cache
        
        # Check cache first
        if cache_enabled and self._cache:
            cache_key = self._cache.generate_key(
                model=self.model,
                system=system,
                user=user_prompt,
                temperature=temp,
                response_format=str(response_format) if response_format else None,
            )
            cached = self._cache.get(cache_key)
            if cached:
                logger.debug(f"Cache hit for request")
                return cached
        
        logger.debug(f"Sending chat request to {self.model}")
        
        try:
            # Build request parameters
            request_params = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temp,
                "max_tokens": tokens,
            }
            
            # Add response_format if specified (forces JSON mode)
            if response_format:
                request_params["response_format"] = response_format
            
            response = self.client.chat.completions.create(**request_params)
            
            content = response.choices[0].message.content
            
            if not content:
                raise ValueError("Empty response from LLM")
            
            # Cache the response
            if cache_enabled and self._cache:
                self._cache.set(cache_key, content)
            
            logger.debug(
                f"Received response: {len(content)} chars, "
                f"tokens: {response.usage.total_tokens if response.usage else 'N/A'}"
            )
            
            return content
            
        except RateLimitError as e:
            logger.warning(f"Rate limit hit, retrying: {e}")
            raise
        except APITimeoutError as e:
            logger.warning(f"API timeout, retrying: {e}")
            raise
        except APIError as e:
            logger.error(f"API error: {e}")
            raise
    
    def _repair_json(self, text: str) -> str:
        """
        Attempt to repair common JSON issues from LLM responses.
        
        Handles:
        - Trailing commas before ] or }
        - Missing commas between elements
        - Unescaped newlines in strings
        - Single quotes instead of double quotes
        - Truncated JSON
        """
        # Remove any trailing content after the last closing brace
        # Find the last balanced closing brace
        brace_count = 0
        bracket_count = 0
        last_valid_idx = len(text)
        
        for i, char in enumerate(text):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and bracket_count == 0:
                    last_valid_idx = i + 1
            elif char == '[':
                bracket_count += 1
            elif char == ']':
                bracket_count -= 1
                if brace_count == 0 and bracket_count == 0:
                    last_valid_idx = i + 1
        
        text = text[:last_valid_idx]
        
        # Fix trailing commas before ] or }
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # Fix missing commas between elements (e.g., "value1" "key2":)
        text = re.sub(r'("|\d|true|false|null)(\s*\n\s*)(")', r'\1,\2\3', text)
        
        # Fix unescaped newlines inside strings (replace with \n)
        # This is tricky - we need to be inside a string
        lines = text.split('\n')
        fixed_lines = []
        in_string = False
        
        for line in lines:
            # Count unescaped quotes to track if we're in a string
            quote_count = 0
            i = 0
            while i < len(line):
                if line[i] == '"' and (i == 0 or line[i-1] != '\\'):
                    quote_count += 1
                i += 1
            
            if in_string and quote_count % 2 == 1:
                # We're ending a string on this line
                in_string = False
                fixed_lines.append(line)
            elif in_string:
                # We're still in a string, this newline should be escaped
                fixed_lines[-1] = fixed_lines[-1] + '\\n' + line
            else:
                fixed_lines.append(line)
                if quote_count % 2 == 1:
                    # We started a string that didn't end
                    in_string = True
        
        return '\n'.join(fixed_lines)
    
    def chat_json(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> dict[str, Any]:
        """
        Send a chat request and parse the response as JSON.
        
        Uses OpenAI's native JSON mode (response_format) to guarantee valid JSON output.
        This eliminates the need for JSON repair in most cases.
        
        Args:
            user_prompt: The user message/prompt (should mention JSON in the prompt)
            system_prompt: System message
            **kwargs: Additional arguments passed to chat()
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            json.JSONDecodeError: If response is not valid JSON (rare with JSON mode)
        """
        # Force JSON mode - this ensures OpenAI returns valid JSON
        response = self.chat(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            response_format={"type": "json_object"},
            **kwargs,
        )
        
        # With JSON mode enabled, the response should always be valid JSON
        # No need for extensive cleanup or repair
        cleaned = response.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            # This should rarely happen with JSON mode enabled
            logger.error(f"JSON parse failed even with json_object mode: {e}")
            logger.error(f"Response: {response}")
            
            # Try one repair attempt as fallback
            try:
                repaired = self._repair_json(cleaned)
                result = json.loads(repaired)
                logger.warning("JSON repair was needed despite json_object mode")
                return result
            except json.JSONDecodeError:
                raise e
    
    def chat_structured(
        self,
        user_prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> T:
        """
        Send a chat request and parse response into a Pydantic model.
        
        Args:
            user_prompt: The user message/prompt
            response_model: Pydantic model class for response
            system_prompt: System message
            **kwargs: Additional arguments passed to chat()
            
        Returns:
            Parsed response as Pydantic model instance
            
        Raises:
            ValidationError: If response doesn't match model schema
        """
        json_response = self.chat_json(user_prompt, system_prompt, **kwargs)
        return response_model.model_validate(json_response)
    
    def count_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        
        Uses a simple heuristic (words * 1.3) since exact token counting
        requires the tiktoken library.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Estimated token count
        """
        # Simple estimation: ~1.3 tokens per word
        words = len(text.split())
        return int(words * 1.3)
    
    def validate_connection(self) -> bool:
        """
        Test the API connection with a simple request.
        
        Returns:
            True if connection is successful
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Say 'OK'"}],
                max_tokens=5,
            )
            return bool(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"Connection validation failed: {e}")
            return False


# Singleton instance
_llm_client: Optional[LLMClient] = None


def get_llm_client(
    reset: bool = False,
    **kwargs,
) -> LLMClient:
    """
    Get the LLM client singleton.
    
    Args:
        reset: If True, create a new instance
        **kwargs: Arguments passed to LLMClient constructor
        
    Returns:
        LLMClient instance
    """
    global _llm_client
    
    if _llm_client is None or reset:
        _llm_client = LLMClient(**kwargs)
    
    return _llm_client
