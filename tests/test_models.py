"""
Unit Tests for LLM Models
"""

import unittest
from unittest.mock import Mock, patch
from src.models.base import BaseLLM, LLMResponse


class TestBaseLLM(unittest.TestCase):
    """Test cases for BaseLLM abstract class"""
    
    def test_llm_response_creation(self):
        """Test LLMResponse dataclass creation"""
        response = LLMResponse(
            content="Test response",
            model="test-model",
            tokens_used=100,
            cost=0.01,
            latency=0.5,
            metadata={"test": "data"}
        )
        
        self.assertEqual(response.content, "Test response")
        self.assertEqual(response.model, "test-model")
        self.assertEqual(response.tokens_used, 100)
        self.assertEqual(response.cost, 0.01)
        self.assertEqual(response.latency, 0.5)
        self.assertIsNotNone(response.metadata)


class TestModelFactory(unittest.TestCase):
    """Test cases for ModelFactory"""
    
    def test_model_provider_mapping(self):
        """Test correct provider mapping for models"""
        from src.utils.model_factory import ModelFactory
        
        self.assertEqual(ModelFactory.get_provider('gpt-5-nano'), 'openai')
        self.assertEqual(ModelFactory.get_provider('claude-3-5-sonnet-20241022'), 'anthropic')
        self.assertEqual(ModelFactory.get_provider('gemini-2.5-flash-lite'), 'google')
        self.assertIsNone(ModelFactory.get_provider('unknown-model'))


if __name__ == '__main__':
    unittest.main()
