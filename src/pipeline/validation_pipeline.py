"""
Validation Pipeline
Main pipeline for panel-based validation
"""

import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import json

from ..models import BaseLLM
from ..aggregators import BaseAggregator, MajorityVoteAggregator, WeightedVoteAggregator
from ..utils.model_factory import ModelFactory


@dataclass
class ValidationResult:
    """Complete validation result"""
    query: str
    answerer_response: str
    answerer_model: str
    validator_results: List[Dict[str, Any]]
    aggregated_verdict: str
    consensus_score: float
    final_confidence: float
    total_cost: float
    total_latency: float
    accepted: bool
    metadata: Dict[str, Any]
    revisions: Optional[List[Dict[str, Any]]] = None  # Track answer revisions


class ValidationPipeline:
    """
    Panel-of-LLMs Validation Pipeline

    Orchestrates the full validation process:
    1. Generate answer with answerer model
    2. Validate with panel of diverse models
    3. Aggregate votes
    4. Make final decision
    """

    def __init__(
        self,
        answerer_model: str,
        validator_models: List[str],
        aggregation_strategy: str = "majority_vote",
        threshold: float = 0.6,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        max_iterations: int = 3
    ):
        """
        Initialize validation pipeline

        Args:
            answerer_model: Model to generate initial answer
            validator_models: List of models for validation panel
            aggregation_strategy: Strategy for vote aggregation
            threshold: Acceptance threshold (0.0 to 1.0)
            temperature: Sampling temperature
            max_tokens: Maximum tokens for generation
        """
        self.answerer_model_name = answerer_model
        self.validator_model_names = validator_models
        self.threshold = threshold
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_iterations = max_iterations

        # Initialize models
        self.answerer = ModelFactory.create_model(answerer_model)
        self.validators = [
            ModelFactory.create_model(model) for model in validator_models
        ]

        # Initialize aggregator
        self.aggregator = self._get_aggregator(aggregation_strategy)

    def _get_aggregator(self, strategy: str) -> BaseAggregator:
        """Get aggregator based on strategy name"""
        strategies = {
            'majority_vote': MajorityVoteAggregator,
            'weighted_vote': WeightedVoteAggregator,
            'confidence_weighted': WeightedVoteAggregator,
        }

        aggregator_class = strategies.get(strategy.lower().replace(' ', '_'))
        if not aggregator_class:
            raise ValueError(f"Unknown aggregation strategy: {strategy}")

        return aggregator_class()

    def validate(
        self,
        query: str,
        context: Optional[str] = None
    ) -> ValidationResult:
        """
        Run full validation pipeline

        Args:
            query: Input query
            context: Optional context

        Returns:
            ValidationResult with complete validation information
        """
        start_time = time.time()
        total_cost = 0.0

        # Step 1: Generate answer
        answer_prompt = query
        if context:
            answer_prompt = f"Context: {context}\n\nQuery: {query}"

        answerer_response = self.answerer.generate(
            answer_prompt,
            temperature=1,
            max_tokens=self.max_tokens,          # keep small for QA (e.g., 128–256)
            system_prompt="Answer concisely in one sentence.",
            request_timeout_s=12.0,             
            app_retries=2,                       
            fail_soft=True,                      
        )

        # Normalize & guard against empty candidate answer
        answer = (getattr(answerer_response, "content", "") or "").strip()
        total_cost += getattr(answerer_response, "cost", 0.0)

        if not answer:
            # Early return: do not proceed to validators if answer is empty
            total_latency = time.time() - start_time
            return ValidationResult(
                query=query,
                answerer_response=answer,
                answerer_model=self.answerer_model_name,
                validator_results=[{
                    'verdict': 'UNCERTAIN',
                    'confidence': 0.0,
                    'rationale': 'Empty candidate answer from answerer; cannot validate.',
                    'model': 'pipeline',
                    'cost': 0.0,
                    'latency': 0.0
                }],
                aggregated_verdict='UNCERTAIN',
                consensus_score=0.0,
                final_confidence=0.0,
                total_cost=total_cost,
                total_latency=total_latency,
                accepted=False,
                metadata={
                    'context': context,
                    'threshold': self.threshold,
                    'num_validators': len(self.validators),
                    'aggregation_metadata': {'reason': 'empty_answer'}
                },
                revisions=None
            )

        # Step 2: Validate with panel
        validator_results: List[Dict[str, Any]] = []
        for validator in self.validators:
            try:
                validation = validator.validate_answer(query, answer)
                validator_results.append(validation)
                total_cost += validation.get('cost', 0.0)
            except Exception as e:
                # Handle validator failures gracefully
                validator_results.append({
                    'verdict': 'UNCERTAIN',
                    'confidence': 0.0,
                    'rationale': f'Validation failed: {str(e)}',
                    'model': getattr(validator, "model_name", "unknown"),
                    'cost': 0.0,
                    'latency': 0.0
                })

        # Step 3: Aggregate votes
        aggregation_result = self.aggregator.aggregate(validator_results)

        # Step 4: Make decision
        # Accept only when we have a non-empty answer AND the majority verdict is CORRECT
        # AND consensus exceeds threshold.
        accepted = (
            bool(answer)
            and str(aggregation_result.verdict).upper() == 'CORRECT'
            and aggregation_result.consensus_score >= self.threshold
        )

        total_latency = time.time() - start_time

        return ValidationResult(
            query=query,
            answerer_response=answer,
            answerer_model=self.answerer_model_name,
            validator_results=validator_results,
            aggregated_verdict=aggregation_result.verdict,
            consensus_score=aggregation_result.consensus_score,
            final_confidence=aggregation_result.confidence,
            total_cost=total_cost,
            total_latency=total_latency,
            accepted=accepted,
            metadata={
                'context': context,
                'threshold': self.threshold,
                'num_validators': len(self.validators),
                'aggregation_metadata': aggregation_result.metadata
            },
            revisions=None
        )

    def validate_with_refinement(
        self,
        query: str,
        context: Optional[str] = None,
        enable_revision: bool = True
    ) -> ValidationResult:
        """
        Run validation with iterative refinement (multi-agent debate).
        
        If validators mark the answer as INCORRECT, the answerer model revises
        its answer based on the validators' feedback, and this repeats until
        the verdict is CORRECT or max_iterations is reached.
        
        Args:
            query: Input query
            context: Optional context
            enable_revision: Whether to enable iterative refinement
            
        Returns:
            ValidationResult with complete validation information including revisions
        """
        start_time = time.time()
        total_cost = 0.0
        revisions = []
        
        # Initial answer generation
        answer_prompt = query
        if context:
            answer_prompt = f"Context: {context}\n\nQuery: {query}"
        
        answer = ""
        iteration = 0
        
        while iteration < self.max_iterations:
            iteration += 1
            
            # Generate or revise answer
            if iteration == 1:
                # First iteration: generate initial answer
                answerer_response = self.answerer.generate(
                    answer_prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    system_prompt="Answer concisely in one sentence.",
                    request_timeout_s=12.0,
                    app_retries=2,
                    fail_soft=True,
                )
                answer = (getattr(answerer_response, "content", "") or "").strip()
                total_cost += getattr(answerer_response, "cost", 0.0)
            else:
                # Subsequent iterations: revise based on feedback
                feedback_prompt = self._build_feedback_prompt(query, answer, validator_results)
                answerer_response = self.answerer.generate(
                    feedback_prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens * 2,  # More tokens for revision
                    system_prompt="You are revising your answer based on feedback. Provide a better, more accurate answer.",
                    request_timeout_s=12.0,
                    app_retries=2,
                    fail_soft=True,
                )
                answer = (getattr(answerer_response, "content", "") or "").strip()
                total_cost += getattr(answerer_response, "cost", 0.0)
            
            if not answer:
                break
            
            # Validate with panel
            validator_results: List[Dict[str, Any]] = []
            for validator in self.validators:
                try:
                    validation = validator.validate_answer(query, answer)
                    validator_results.append(validation)
                    total_cost += validation.get('cost', 0.0)
                except Exception as e:
                    validator_results.append({
                        'verdict': 'UNCERTAIN',
                        'confidence': 0.0,
                        'rationale': f'Validation failed: {str(e)}',
                        'model': getattr(validator, "model_name", "unknown"),
                        'cost': 0.0,
                        'latency': 0.0
                    })
            
            # Aggregate votes
            aggregation_result = self.aggregator.aggregate(validator_results)
            
            # Record this iteration
            revisions.append({
                'iteration': iteration,
                'answer': answer,
                'verdict': aggregation_result.verdict,
                'consensus_score': aggregation_result.consensus_score,
                'validator_results': validator_results
            })
            
            # Check if we have consensus
            verdict = str(aggregation_result.verdict).upper()
            has_consensus = aggregation_result.consensus_score >= self.threshold
            
            if has_consensus:
                # We have consensus - stop refining
                # If it's CORRECT with consensus, we'll accept it in the final decision
                # If it's INCORRECT with consensus, no point refining further
                break
            
            # If there's no consensus and revision is disabled, stop
            if not enable_revision:
                break
            
            # Only refine if there's no consensus among the panel
            # Continue to next iteration to refine the answer
        
        # Final decision
        final_verdict = revisions[-1]['verdict'] if revisions else 'UNCERTAIN'
        final_consensus = revisions[-1]['consensus_score'] if revisions else 0.0
        final_validator_results = revisions[-1]['validator_results'] if revisions else []
        
        accepted = (
            bool(answer)
            and str(final_verdict).upper() == 'CORRECT'
            and final_consensus >= self.threshold
        )
        
        total_latency = time.time() - start_time
        
        return ValidationResult(
            query=query,
            answerer_response=answer,
            answerer_model=self.answerer_model_name,
            validator_results=final_validator_results,
            aggregated_verdict=final_verdict,
            consensus_score=final_consensus,
            final_confidence=aggregation_result.confidence if revisions else 0.0,
            total_cost=total_cost,
            total_latency=total_latency,
            accepted=accepted,
            metadata={
                'context': context,
                'threshold': self.threshold,
                'num_validators': len(self.validators),
                'aggregation_metadata': aggregation_result.metadata if revisions else {},
                'num_iterations': iteration,
                'revisions_enabled': enable_revision
            },
            revisions=revisions
        )
    
    def _build_feedback_prompt(self, query: str, current_answer: str, validator_results: List[Dict[str, Any]]) -> str:
        """Build a prompt for answer revision based on validator feedback when there's no consensus."""
        feedback_lines = []
        
        # Include all validators' feedback since there's no consensus
        for idx, result in enumerate(validator_results, 1):
            verdict = result.get('verdict', 'UNCERTAIN')
            rationale = result.get('rationale', '')
            confidence = result.get('confidence', 0.0)
            
            verdict_emoji = "🟢" if verdict == "CORRECT" else "🔴" if verdict == "INCORRECT" else "🟡"
            feedback_lines.append(f"Validator {idx} ({verdict_emoji} {verdict}, Confidence: {confidence:.2f}): {rationale}")
        
        feedback_text = "\n".join(feedback_lines) if feedback_lines else "No specific feedback provided."
        
        prompt = f"""Original Query: {query}

Your Previous Answer: {current_answer}

Feedback from Validators (there is NO CONSENSUS among them - opinions are divided):
{feedback_text}

Please revise your answer to address the concerns raised by the validators and aim for higher consensus. Provide a more accurate and complete answer."""
        
        return prompt
    
    def validate_on_answer(self, query: str, answer_text: str) -> ValidationResult:
        """Validate a provided answer without regenerating it.

        Runs the validator panel against the given answer_text and aggregates
        the verdicts using the configured aggregator and threshold.
        """
        start = time.time()
        total_cost = 0.0

        # Normalize & guard against empty provided answer
        answer = (answer_text or "").strip()
        if not answer:
            return ValidationResult(
                query=query,
                answerer_response=answer,
                answerer_model=self.answerer_model_name,
                validator_results=[{
                    "verdict": "UNCERTAIN",
                    "confidence": 0.0,
                    "rationale": "Empty candidate answer provided; cannot validate.",
                    "model": "pipeline",
                    "cost": 0.0,
                    "latency": 0.0
                }],
                aggregated_verdict="UNCERTAIN",
                consensus_score=0.0,
                final_confidence=0.0,
                total_cost=0.0,
                total_latency=time.time() - start,
                accepted=False,
                metadata={
                    "threshold": self.threshold,
                    "num_validators": len(self.validators),
                    "aggregation_metadata": {"reason": "empty_answer"}
                },
                revisions=None
            )

        # Validate with panel
        validator_results: List[Dict[str, Any]] = []
        for v in self.validators:
            try:
                r = v.validate_answer(query, answer)
                validator_results.append(r)
                total_cost += r.get("cost", 0.0)
            except Exception as e:
                validator_results.append({
                    "verdict": "UNCERTAIN",
                    "confidence": 0.0,
                    "rationale": f"Validation failed: {e}",
                    "model": getattr(v, "model_name", "unknown"),
                    "cost": 0.0,
                    "latency": 0.0
                })

        agg = self.aggregator.aggregate(validator_results)
        accepted = (
            bool(answer)
            and str(agg.verdict).upper() == "CORRECT"
            and agg.consensus_score >= self.threshold
        )

        return ValidationResult(
            query=query,
            answerer_response=answer,
            answerer_model=self.answerer_model_name,
            validator_results=validator_results,
            aggregated_verdict=agg.verdict,
            consensus_score=agg.consensus_score,
            final_confidence=agg.confidence,
            total_cost=total_cost,
            total_latency=time.time() - start,
            accepted=accepted,
            metadata={
                "threshold": self.threshold,
                "num_validators": len(self.validators),
                "aggregation_metadata": agg.metadata,
            },
            revisions=None
        )

    def to_dict(self, result: ValidationResult) -> Dict[str, Any]:
        """Convert ValidationResult to dictionary"""
        return asdict(result)

    def to_json(self, result: ValidationResult) -> str:
        """Convert ValidationResult to JSON string"""
        return json.dumps(self.to_dict(result), indent=2)
