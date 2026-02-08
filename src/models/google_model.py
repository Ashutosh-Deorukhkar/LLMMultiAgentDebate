"""
Google Model Implementation
Wrapper for Google Gemini models
"""

import time
from typing import Dict, Any
from .base import BaseLLM, LLMResponse


class GoogleModel(BaseLLM):
    """Google Gemini model implementation"""
    
    # Pricing per 1M tokens (input/output) - as of 2024
    PRICING = {
        'gemini-2.5-flash-lite': (0.10, 0.40),
    }
    
    def __init__(self, model_name: str, api_key: str, **kwargs):
        super().__init__(model_name, api_key, **kwargs)
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Google Generative AI client"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.client = genai.GenerativeModel(self.model_name)
        except ImportError:
            raise ImportError("google-generativeai package not installed. Run: pip install google-generativeai")
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> LLMResponse:
        """Generate response using Google Generative AI API"""
        start_time = time.time()
        
        try:
            generation_config = {
                'temperature': temperature,
                'max_output_tokens': max_tokens,
            }
            generation_config.update(kwargs)
            
            response = self.client.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            latency = time.time() - start_time
            content = response.text
            
            # Google API doesn't always provide token counts
            # Rough estimation: ~4 characters per token
            estimated_tokens = len(prompt + content) // 4
            input_tokens = len(prompt) // 4
            output_tokens = len(content) // 4
            
            cost = self._calculate_cost(input_tokens, output_tokens)
            
            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=estimated_tokens,
                cost=cost,
                latency=latency,
                metadata={
                    'input_tokens': input_tokens,
                    'output_tokens': output_tokens,
                    'finish_reason': 'complete'
                }
            )
        
        except Exception as e:
            raise RuntimeError(f"Google API error: {str(e)}")
    
    def validate_answer(
        self,
        query: str,
        answer: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Validate an answer using Google model"""
        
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
