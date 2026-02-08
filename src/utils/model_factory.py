"""
Model Factory
Factory for creating LLM instances
"""

from typing import Optional
from ..models import BaseLLM, OpenAIModel, AnthropicModel, GoogleModel
from .config_loader import ConfigLoader


class ModelFactory:
    """Factory for creating LLM model instances"""
    
    # Model provider mapping
    MODEL_PROVIDERS = {
        'gpt-5-nano': 'openai',
        'claude-3-5-sonnet-20241022': 'anthropic',
        'claude-3-opus-20240229': 'anthropic',
        'claude-3-sonnet-20240229': 'anthropic',
        'claude-3-haiku-20240307': 'anthropic',
        'gemini-2.5-flash-lite': 'google',
    }
    
    @classmethod
    def create_model(cls, model_name: str, api_key: Optional[str] = None) -> BaseLLM:
        """
        Create an LLM model instance
        
        Args:
            model_name: Name of the model
            api_key: API key (if None, loads from config)
            
        Returns:
            LLM model instance
            
        Raises:
            ValueError: If model is not supported or API key is missing
        """
        # Determine provider
        provider = cls.MODEL_PROVIDERS.get(model_name)
        
        if not provider:
            raise ValueError(f"Unsupported model: {model_name}")
        
        # Get API key
        if api_key is None:
            api_key = ConfigLoader.get_api_key(provider)
        
        if not api_key:
            raise ValueError(f"API key not configured for provider: {provider}")
        
        # Create model instance
        if provider == 'openai':
            return OpenAIModel(model_name, api_key)
        elif provider == 'anthropic':
            return AnthropicModel(model_name, api_key)
        elif provider == 'google':
            return GoogleModel(model_name, api_key)
        else:
            raise ValueError(f"Provider not implemented: {provider}")
    
    @classmethod
    def get_available_models(cls) -> list:
        """
        Get list of available models based on configured API keys
        
        Returns:
            List of available model names
        """
        available = []
        
        for model, provider in cls.MODEL_PROVIDERS.items():
            if ConfigLoader.is_provider_configured(provider):
                available.append(model)
        
        return available
    
    @classmethod
    def get_provider(cls, model_name: str) -> Optional[str]:
        """
        Get provider for a model
        
        Args:
            model_name: Name of the model
            
        Returns:
            Provider name or None
        """
        return cls.MODEL_PROVIDERS.get(model_name)
