"""
Tests for LLM Client.

Tests OpenAI GPT-4.1 integration in services/llm_client.py.
"""

import json
import pytest
from unittest.mock import MagicMock, patch, AsyncMock

from services.llm_client import LLMClient


# Module-level fixture available to all test classes
@pytest.fixture
def mock_openai():
    """Mock OpenAI client."""
    with patch("services.llm_client.OpenAI") as mock:
        mock_client = MagicMock()
        mock.return_value = mock_client
        yield mock_client


class TestLLMClient:
    """Test suite for LLMClient class."""

    @pytest.fixture
    def llm_client(self, mock_openai):
        """Create LLM client with mocked OpenAI."""
        client = LLMClient(
            api_key="test-key",
            use_cache=False
        )
        return client

    def test_client_initialization(self, llm_client):
        """Test client initializes with correct settings."""
        assert llm_client is not None
        assert llm_client.api_key == "test-key"
        assert llm_client.model == "gpt-4.1"
        assert llm_client.temperature == 0.1

    def test_client_requires_api_key(self, mock_openai):
        """Test client raises error without API key."""
        with pytest.raises(ValueError, match="API key"):
            LLMClient(api_key="", use_cache=False)

    def test_chat_completion(self, llm_client, mock_openai):
        """Test basic chat completion."""
        # Mock response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = llm_client.chat("Test prompt")
        
        assert result == "Test response"
        assert mock_openai.chat.completions.create.called

    def test_chat_json_response(self, llm_client, mock_openai):
        """Test JSON response parsing."""
        # Mock JSON response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        test_json = {"key": "value", "number": 42}
        mock_response.choices[0].message.content = json.dumps(test_json)
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = llm_client.chat_json("Test prompt")
        
        assert result == test_json
        assert isinstance(result, dict)

    def test_retry_on_rate_limit(self, llm_client, mock_openai):
        """Test retry logic on rate limit errors."""
        from openai import RateLimitError
        
        # First call raises rate limit, second succeeds
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Success"
        
        mock_openai.chat.completions.create.side_effect = [
            RateLimitError("Rate limit", response=MagicMock(), body=None),
            mock_response
        ]
        
        # Should retry and eventually succeed
        with patch("time.sleep"):  # Mock sleep to speed up test
            result = llm_client.chat("Test")
            assert result == "Success"

    def test_structured_output(self, llm_client, mock_openai):
        """Test structured output with Pydantic models."""
        from pydantic import BaseModel
        
        class TestModel(BaseModel):
            name: str
            value: int
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"name": "test", "value": 123}'
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = llm_client.chat_structured("Test", response_model=TestModel)
        
        assert result.name == "test"
        assert result.value == 123


class TestLLMClientCaching:
    """Test LLM response caching."""

    @pytest.fixture
    def cached_client(self, mock_openai):
        """Create client with caching enabled."""
        with patch("services.llm_client.get_cache_service"):
            client = LLMClient(
                api_key="test-key",
                use_cache=True
            )
            yield client

    def test_cache_hit(self, cached_client, mock_openai):
        """Test cache hit returns cached response."""
        # Mock cache service
        with patch.object(cached_client, "_cache") as mock_cache:
            mock_cache.get.return_value = "Cached response"
            
            result = cached_client.chat("Test prompt")
            
            assert result == "Cached response"
            # Should not call OpenAI API
            assert not mock_openai.chat.completions.create.called

    def test_cache_miss(self, cached_client, mock_openai):
        """Test cache miss calls API and stores result."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Fresh response"
        mock_openai.chat.completions.create.return_value = mock_response
        
        with patch.object(cached_client, "_cache") as mock_cache:
            mock_cache.get.return_value = None
            
            result = cached_client.chat("Test prompt")
            
            assert result == "Fresh response"
            # Should call API
            assert mock_openai.chat.completions.create.called
            # Should store in cache
            assert mock_cache.set.called


class TestLLMClientPrompts:
    """Test prompt handling."""

    @pytest.fixture
    def client(self, mock_openai):
        """Create LLM client."""
        return LLMClient(api_key="test-key", use_cache=False)

    def test_system_prompt_included(self, client, mock_openai):
        """Test system prompt is included in requests."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_openai.chat.completions.create.return_value = mock_response
        
        client.chat("User prompt")
        
        # Verify system prompt was included
        call_args = mock_openai.chat.completions.create.call_args
        messages = call_args[1]["messages"]
        assert any(msg["role"] == "system" for msg in messages)

    def test_temperature_control(self, client, mock_openai):
        """Test temperature setting is passed to API."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_openai.chat.completions.create.return_value = mock_response
        
        client.chat("Test")
        
        call_args = mock_openai.chat.completions.create.call_args
        assert call_args[1]["temperature"] == 0.1

    def test_max_tokens_setting(self, client, mock_openai):
        """Test max tokens setting is passed to API."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_openai.chat.completions.create.return_value = mock_response
        
        client.chat("Test")
        
        call_args = mock_openai.chat.completions.create.call_args
        assert call_args[1]["max_tokens"] == 4096


class TestLLMClientErrorHandling:
    """Test error handling and edge cases."""

    @pytest.fixture
    def client(self, mock_openai):
        """Create LLM client."""
        return LLMClient(api_key="test-key", use_cache=False)

    def test_invalid_json_response(self, client, mock_openai):
        """Test handling of invalid JSON in response."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Not valid JSON {{"
        mock_openai.chat.completions.create.return_value = mock_response
        
        with pytest.raises(json.JSONDecodeError):
            client.chat_json("Test")

    def test_empty_response(self, client, mock_openai):
        """Test handling of empty response."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = ""
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = client.chat("Test")
        assert result == ""

    def test_api_timeout(self, client, mock_openai):
        """Test handling of API timeout."""
        from openai import APITimeoutError
        
        mock_openai.chat.completions.create.side_effect = APITimeoutError(
            "Timeout"
        )
        
        with patch("time.sleep"):
            with pytest.raises(APITimeoutError):
                client.chat("Test")

    def test_network_error(self, client, mock_openai):
        """Test handling of network errors."""
        from openai import APIConnectionError
        
        mock_openai.chat.completions.create.side_effect = APIConnectionError(
            "Connection failed", request=MagicMock()
        )
        
        with pytest.raises(APIConnectionError):
            client.chat("Test")
