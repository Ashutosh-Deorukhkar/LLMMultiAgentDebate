"""
Configuration Loader
Utilities for loading API keys and configuration
"""

import json
from pathlib import Path
from typing import Dict, Optional


class ConfigLoader:
    """Utility class for loading configuration and API keys"""
    
    CONFIG_DIR = Path("config")
    API_KEYS_FILE = CONFIG_DIR / "api_keys.json"
    
    @classmethod
    def load_api_keys(cls) -> Dict[str, str]:
        """
        Load API keys from configuration file
        
        Returns:
            Dictionary of API keys
        """
        if not cls.API_KEYS_FILE.exists():
            return {}
        
        try:
            with open(cls.API_KEYS_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    
    @classmethod
    def get_api_key(cls, provider: str) -> Optional[str]:
        """
        Get API key for a specific provider
        
        Args:
            provider: Provider name (openai, anthropic, google)
            
        Returns:
            API key if available, None otherwise
        """
        keys = cls.load_api_keys()
        return keys.get(provider)
    
    @classmethod
    def save_api_keys(cls, keys: Dict[str, str]) -> None:
        """
        Save API keys to configuration file
        
        Args:
            keys: Dictionary of API keys
        """
        cls.CONFIG_DIR.mkdir(exist_ok=True)
        
        with open(cls.API_KEYS_FILE, 'w') as f:
            json.dump(keys, f, indent=2)
    
    @classmethod
    def is_provider_configured(cls, provider: str) -> bool:
        """
        Check if a provider is configured
        
        Args:
            provider: Provider name
            
        Returns:
            True if API key exists, False otherwise
        """
        key = cls.get_api_key(provider)
        return key is not None and len(key) > 0
