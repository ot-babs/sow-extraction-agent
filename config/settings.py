"""
Application Settings.

This module manages all application configuration using environment variables
and Pydantic settings management.

Configuration includes:
- OpenAI API settings
- Caching configuration
- Application behavior settings
- File paths and directories
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden via environment variables or .env file.
    Environment variables should be prefixed with the setting name in uppercase.
    
    Example:
        OPENAI_API_KEY=sk-...
        OPENAI_MODEL=gpt-4.1
        CACHE_ENABLED=true
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # =========================================================================
    # OpenAI API Configuration
    # =========================================================================
    
    openai_api_key: str = Field(
        default="",
        description="OpenAI API key for GPT-4.1 access"
    )
    openai_model: str = Field(
        default="gpt-4.1",
        description="OpenAI model to use for extraction"
    )
    openai_temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="Temperature for LLM responses (lower = more deterministic)"
    )
    openai_max_tokens: int = Field(
        default=4096,
        ge=1,
        description="Maximum tokens in LLM response"
    )
    openai_timeout: int = Field(
        default=120,
        ge=1,
        description="Timeout in seconds for API calls"
    )
    
    # =========================================================================
    # Caching Configuration
    # =========================================================================
    
    cache_enabled: bool = Field(
        default=True,
        description="Enable/disable LLM response caching"
    )
    cache_dir: str = Field(
        default=".cache",
        description="Directory for cache storage"
    )
    cache_ttl_hours: int = Field(
        default=24,
        ge=1,
        description="Cache time-to-live in hours"
    )
    
    # =========================================================================
    # Application Settings
    # =========================================================================
    
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    max_batch_size: int = Field(
        default=10,
        ge=1,
        description="Maximum documents for batch processing"
    )
    confidence_threshold_high: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="Threshold for high confidence classification"
    )
    confidence_threshold_medium: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Threshold for medium confidence classification"
    )
    
    # =========================================================================
    # File Paths
    # =========================================================================
    
    knowledge_base_path: str = Field(
        default="knowledge_base",
        description="Path to knowledge base directory"
    )
    training_data_path: str = Field(
        default="training_data",
        description="Path to training data directory"
    )
    holdout_data_path: str = Field(
        default="holdout_data",
        description="Path to holdout data directory"
    )
    outputs_path: str = Field(
        default="outputs",
        description="Path for generated output files"
    )
    
    # =========================================================================
    # Methods
    # =========================================================================
    
    @property
    def base_dir(self) -> Path:
        """Get the base directory of the project."""
        return Path(__file__).parent.parent
    
    @property
    def cache_path(self) -> Path:
        """Get the full path to the cache directory."""
        return self.base_dir / self.cache_dir
    
    @property
    def knowledge_base_full_path(self) -> Path:
        """Get the full path to the knowledge base."""
        return self.base_dir / self.knowledge_base_path
    
    @property
    def sow_schema_path(self) -> Path:
        """Get the path to the SOW schema JSON file."""
        return self.knowledge_base_full_path / "sow_schema.json"
    
    @property
    def outputs_full_path(self) -> Path:
        """Get the full path to the outputs directory."""
        return self.base_dir / self.outputs_path
    
    def validate_api_key(self) -> bool:
        """
        Check if the OpenAI API key is configured.
        
        Returns:
            True if API key is set, False otherwise
        """
        return bool(self.openai_api_key and self.openai_api_key.strip())
    
    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self.outputs_full_path.mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """
    Get the application settings singleton.
    
    Uses lru_cache to ensure settings are loaded only once.
    
    Returns:
        Settings instance
    """
    return Settings()


# Convenience function for quick access
def get_api_key() -> str:
    """Get the OpenAI API key."""
    return get_settings().openai_api_key


def get_model() -> str:
    """Get the configured OpenAI model name."""
    return get_settings().openai_model
