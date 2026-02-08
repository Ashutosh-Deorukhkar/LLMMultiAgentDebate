"""
Weighted Vote Aggregator
Confidence-weighted voting among validators
"""

from typing import List, Dict, Any
from collections import defaultdict
from .base import BaseAggregator, AggregationResult


class WeightedVoteAggregator(BaseAggregator):
    """Confidence-weighted vote aggregation"""
    
    def aggregate(self, validator_results: List[Dict[str, Any]]) -> AggregationResult:
        """
        Aggregate votes using confidence weighting
        
        Args:
            validator_results: List of validator results
            
        Returns:
            AggregationResult with weighted verdict
        """
        if not validator_results:
            return AggregationResult(
                verdict="UNCERTAIN",
                confidence=0.0,
                consensus_score=0.0,
                individual_votes=[],
                metadata={'reason': 'No validators'}
            )
        
        # Calculate weighted scores for each verdict
        verdict_scores = defaultdict(float)
        total_confidence = 0.0
        
        for result in validator_results:
            verdict = result['verdict']
            confidence = result['confidence']
            verdict_scores[verdict] += confidence
            total_confidence += confidence
        
        # Normalize scores
        if total_confidence > 0:
            for verdict in verdict_scores:
                verdict_scores[verdict] /= total_confidence
        
        # Get verdict with highest weighted score
        if verdict_scores:
            winning_verdict = max(verdict_scores.items(), key=lambda x: x[1])[0]
            winning_score = verdict_scores[winning_verdict]
        else:
            winning_verdict = "UNCERTAIN"
            winning_score = 0.0
        
        # Calculate average confidence
        avg_confidence = total_confidence / len(validator_results) if validator_results else 0.0
        
        # Consensus score is the winning verdict's normalized score
        consensus_score = winning_score
        
        return AggregationResult(
            verdict=winning_verdict,
            confidence=avg_confidence,
            consensus_score=consensus_score,
            individual_votes=validator_results,
            metadata={
                'weighted_scores': dict(verdict_scores),
                'total_confidence': total_confidence
            }
        )
