"""
Base LLM Interface
Abstract base class for all LLM implementations
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Standardized LLM response format"""
    content: str
    model: str
    tokens_used: int
    cost: float
    latency: float
    metadata: Dict[str, Any] = None


class BaseLLM(ABC):
    """Abstract base class for LLM implementations"""
    
    def __init__(self, model_name: str, api_key: str, **kwargs):
        """
        Initialize LLM model
        
        Args:
            model_name: Name/identifier of the model
            api_key: API key for authentication
            **kwargs: Additional model-specific parameters
        """
        self.model_name = model_name
        self.api_key = api_key
        self.config = kwargs
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> LLMResponse:
        """
        Generate a response from the LLM
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional generation parameters
            
        Returns:
            LLMResponse object containing the generated text and metadata
        """
        pass
    
    @abstractmethod
    def validate_answer(
        self,
        query: str,
        answer: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Validate an answer to a query
        
        Args:
            query: Original query
            answer: Answer to validate
            **kwargs: Additional validation parameters
            
        Returns:
            Dictionary containing validation verdict, confidence, and rationale
        """
        pass
    
    def estimate_cost(self, tokens: int) -> float:
        """
        Estimate cost based on token usage
        
        Args:
            tokens: Number of tokens
            
        Returns:
            Estimated cost in USD
        """
        # Override in subclasses with specific pricing
        return 0.0
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(model={self.model_name})"
