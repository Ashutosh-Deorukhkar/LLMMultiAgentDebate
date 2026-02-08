"""
Anthropic Model Implementation
Wrapper for Anthropic Claude models
"""

import time
from typing import Dict, Any
from .base import BaseLLM, LLMResponse


class AnthropicModel(BaseLLM):
    """Anthropic Claude model implementation"""
    
    # Pricing per 1M tokens (input/output) - as of 2024
    PRICING = {
        'claude-3-5-sonnet-20241022': (3.00, 15.00),
        'claude-3-opus-20240229': (15.00, 75.00),
        'claude-3-sonnet-20240229': (3.00, 15.00),
        'claude-3-haiku-20240307': (0.25, 1.25)
    }
    
    def __init__(self, model_name: str, api_key: str, **kwargs):
        super().__init__(model_name, api_key, **kwargs)
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Anthropic client"""
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> LLMResponse:
        """Generate response using Anthropic API"""
        start_time = time.time()
        
        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                **kwargs
            )
            
            latency = time.time() - start_time
            content = response.content[0].text
            
            # Calculate tokens and cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            tokens_used = input_tokens + output_tokens
            cost = self._calculate_cost(input_tokens, output_tokens)
            
            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=tokens_used,
                cost=cost,
                latency=latency,
                metadata={
                    'input_tokens': input_tokens,
                    'output_tokens': output_tokens,
                    'stop_reason': response.stop_reason
                }
            )
        
        except Exception as e:
            raise RuntimeError(f"Anthropic API error: {str(e)}")
    
    def validate_answer(
        self,
        query: str,
        answer: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Validate an answer using Anthropic model"""
        
        validation_prompt = f"""You are a fact-checker evaluating the accuracy of an answer.

Query: {query}

Answer to validate: {answer}

Please evaluate this answer and provide:
1. A verdict (CORRECT, INCORRECT, or UNCERTAIN)
2. A confidence score (0.0 to 1.0)
3. A brief rationale explaining your verdict

Format your response as:
VERDICT: [verdict]
CONFIDENCE: [score]
RATIONALE: [explanation]"""
        
        response = self.generate(validation_prompt, temperature=0.3, **kwargs)
        
        # Parse response
        content = response.content
        verdict = "UNCERTAIN"
        confidence = 0.5
        rationale = content
        
        # Extract verdict
        if "VERDICT:" in content:
            verdict_line = [line for line in content.split('\n') if 'VERDICT:' in line][0]
            verdict = verdict_line.split('VERDICT:')[1].strip().split()[0].upper()
        
        # Extract confidence
        if "CONFIDENCE:" in content:
            conf_line = [line for line in content.split('\n') if 'CONFIDENCE:' in line][0]
            try:
                confidence = float(conf_line.split('CONFIDENCE:')[1].strip().split()[0])
            except:
                confidence = 0.5
        
        # Extract rationale
        if "RATIONALE:" in content:
            rationale = content.split('RATIONALE:')[1].strip()
        
        return {
            'verdict': verdict,
            'confidence': confidence,
            'rationale': rationale,
            'model': self.model_name,
            'cost': response.cost,
            'latency': response.latency
        }
    
    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost based on token usage"""
        if self.model_name in self.PRICING:
            input_price, output_price = self.PRICING[self.model_name]
            # Prices are per 1M tokens
            cost = (input_tokens / 1_000_000 * input_price) + (output_tokens / 1_000_000 * output_price)
            return cost
        return 0.0
    
    def estimate_cost(self, tokens: int) -> float:
        """Estimate cost for given tokens (assumes 50/50 input/output split)"""
        if self.model_name in self.PRICING:
            input_price, output_price = self.PRICING[self.model_name]
            avg_price = (input_price + output_price) / 2
            return tokens / 1_000_000 * avg_price
        return 0.0
