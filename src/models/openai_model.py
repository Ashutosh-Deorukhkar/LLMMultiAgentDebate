"""
OpenAI Model Implementation
Wrapper for OpenAI GPT models + robust timeouts/retries/logging
"""

import time
import logging
from typing import Dict, Any, Optional, Tuple, Type
from .base import BaseLLM, LLMResponse

# ---------- logging setup ----------
logger = logging.getLogger("llm.openai")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
# -----------------------------------

def _trunc(s: Optional[str], n: int = 200) -> str:
    s = (s or "")
    return s if len(s) <= n else s[:n] + "…"

class OpenAIModel(BaseLLM):
    """OpenAI GPT model implementation"""

    # Pricing per 1K tokens (input/output)
    PRICING = {
        'gpt-5-nano': (0.00005, 0.0004),
    }

    def __init__(
        self,
        model_name: str,
        api_key: str,
        *,
        client_timeout_s: float = 25.0,      # handshake+read budget
        client_max_retries: int = 2,         # transport-level retries
        **kwargs
    ):
        super().__init__(model_name, api_key, **kwargs)
        self.client = None
        self.client_timeout_s = client_timeout_s
        self.client_max_retries = client_max_retries
        self._initialize_client()

    def _initialize_client(self):
        """Initialize OpenAI client with timeouts & retries"""
        try:
            from openai import OpenAI
            # OpenAI SDK supports timeout + max_retries; uses httpx under the hood
            self.client = OpenAI(
                api_key=self.api_key,
                timeout=self.client_timeout_s,
                max_retries=self.client_max_retries,
            )
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

    def _request_with_retries(
        self,
        *,
        messages,
        temperature: float,
        max_completion_tokens: int,
        request_timeout_s: float,
        extra_kwargs: Dict[str, Any],
        system_prompt_present: bool,
        user_prompt_preview: str,
        max_attempts: int = 3,
        backoff_base: float = 0.75,
    ):
        """Application-level retries with backoff for connect/read timeouts."""
        from openai import APITimeoutError
        import httpx

        attempt = 0
        last_exc: Optional[BaseException] = None

        # allow a quick fallback to a smaller completion on final attempt
        original_mct = max_completion_tokens

        while attempt < max_attempts:
            attempt += 1
            mct = original_mct if attempt < max_attempts else max(64, min(original_mct, 128))
            t0 = time.time()
            try:
                logger.info(
                    "OpenAI.create attempt=%d/%d | model=%s temp=%.2f mct=%d req_to=%.1fs | system=%s | prompt[0:120]=%s",
                    attempt, max_attempts, self.model_name, temperature, mct, request_timeout_s,
                    system_prompt_present, user_prompt_preview
                )
                resp = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=temperature,
                    max_completion_tokens=mct,
                    timeout=request_timeout_s,   # request-level timeout
                    **extra_kwargs
                )
                latency = time.time() - t0
                return resp, latency
            except (APITimeoutError, httpx.ConnectTimeout, httpx.ReadTimeout) as e:
                last_exc = e
                wait = backoff_base * (2 ** (attempt - 1))
                logger.warning(
                    "OpenAI.create timeout (%s) on attempt %d/%d; backing off for %.2fs",
                    e.__class__.__name__, attempt, max_attempts, wait
                )
                time.sleep(wait)
            except Exception as e:
                last_exc = e
                logger.exception("OpenAI.create unexpected error on attempt %d/%d", attempt, max_attempts)
                break

        # retries exhausted
        raise last_exc if last_exc else RuntimeError("Unknown OpenAI error")

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        system_prompt: Optional[str] = None,
        *,
        request_timeout_s: float = 20.0,     # per-request budget
        app_retries: int = 3,                # application-level retries
        fail_soft: bool = False,             # return blank LLMResponse instead of raising
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using OpenAI API with robust timeouts & retries.

        Args:
            prompt: user content
            temperature: sampling temperature
            max_tokens: desired completion tokens
            system_prompt: optional system message
            request_timeout_s: per-request timeout
            app_retries: number of application-level retries
            fail_soft: if True, return empty content on errors instead of raising
        """
        start_time = time.time()
        mct = max(1, int(max_tokens))

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        user_preview = _trunc(prompt, 120)

        try:
            resp, latency_rpc = self._request_with_retries(
                messages=messages,
                temperature=temperature,
                max_completion_tokens=mct,
                request_timeout_s=request_timeout_s,
                extra_kwargs=kwargs,
                system_prompt_present=bool(system_prompt),
                user_prompt_preview=user_preview,
                max_attempts=max(1, app_retries),
            )

            choice = resp.choices[0]
            content = (getattr(choice.message, "content", "") or "").strip()
            finish_reason = getattr(choice, "finish_reason", None)

            usage = getattr(resp, "usage", None) or {}
            input_tokens = getattr(usage, "prompt_tokens", None) or getattr(usage, "input_tokens", 0) or 0
            output_tokens = getattr(usage, "completion_tokens", None) or getattr(usage, "output_tokens", 0) or 0
            tokens_used = getattr(usage, "total_tokens", None) or (input_tokens + output_tokens)

            cost = self._calculate_cost(input_tokens, output_tokens)

            logger.info(
                "OpenAI.generate done | model=%s finish=%s input_tok=%s output_tok=%s total_tok=%s "
                "| rpc_latency=%.2fs | content[0:120]=%s",
                self.model_name, finish_reason, input_tokens, output_tokens, tokens_used,
                latency_rpc, _trunc(content, 120)
            )

            if not content:
                logger.warning(
                    "OpenAI.generate BLANK content | model=%s finish=%s input_tok=%s output_tok=%s mct=%d",
                    self.model_name, finish_reason, input_tokens, output_tokens, mct
                )

            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=tokens_used,
                cost=cost,
                latency=time.time() - start_time,
                metadata={
                    'input_tokens': input_tokens,
                    'output_tokens': output_tokens,
                    'finish_reason': finish_reason
                }
            )

        except Exception as e:
            logger.error("OpenAI.generate failed | %s", repr(e))
            if fail_soft:
                # Return an empty response (pipeline will treat as UNCERTAIN and not crash)
                return LLMResponse(
                    content="",
                    model=self.model_name,
                    tokens_used=0,
                    cost=0.0,
                    latency=time.time() - start_time,
                    metadata={'error': str(e), 'soft_failed': True}
                )
            # Preserve previous behavior: bubble up as RuntimeError
            raise RuntimeError(f"OpenAI API error: {str(e)}")

    def validate_answer(
        self,
        query: str,
        answer: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Validate an answer using OpenAI model (strict evaluative prompt)."""

        system_prompt = (
            "You are a strict evaluator. Do NOT answer the question yourself. "
            "Given QUESTION and CANDIDATE_ANSWER, output exactly one of: "
            "CORRECT, INCORRECT, or UNCERTAIN. Keep output format exactly as requested."
        )

        validation_prompt = f"""QUESTION:
{query}

CANDIDATE_ANSWER:
{answer}

Respond in this exact format:
VERDICT: <CORRECT|INCORRECT|UNCERTAIN>
CONFIDENCE: <0.0-1.0>
RATIONALE: <brief, 1-2 sentences>"""

        # deterministic, tiny completion, short timeout, soft-fail so panel can continue
        response = self.generate(
            validation_prompt,
            temperature=0.0,
            max_tokens=48,
            system_prompt=system_prompt,
            request_timeout_s=12.0,
            app_retries=2,
            fail_soft=True,
            **kwargs
        )

        content = response.content or ""
        verdict = "UNCERTAIN"
        confidence = 0.5
        rationale = content

        try:
            for line in content.splitlines():
                u = line.upper()
                if u.startswith("VERDICT:"):
                    v = line.split(":", 1)[1].strip().upper()
                    if v == "CORRECT": verdict = "CORRECT"
                    elif v == "INCORRECT": verdict = "INCORRECT"
                    elif v == "UNCERTAIN": verdict = "UNCERTAIN"
                elif u.startswith("CONFIDENCE:"):
                    try:
                        confidence = float(line.split(":", 1)[1].strip())
                    except Exception:
                        pass
                elif u.startswith("RATIONALE:"):
                    rationale = line.split(":", 1)[1].strip()
        except Exception:
            pass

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
            ip, op = self.PRICING[self.model_name]
            return (input_tokens / 1000 * ip) + (output_tokens / 1000 * op)
        return 0.0

    def estimate_cost(self, tokens: int) -> float:
        """Estimate cost for given tokens (assumes 50/50 split)"""
        if self.model_name in self.PRICING:
            ip, op = self.PRICING[self.model_name]
            return tokens / 1000 * ((ip + op) / 2)
        return 0.0
