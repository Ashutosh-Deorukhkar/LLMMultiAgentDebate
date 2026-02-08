"""
Majority Vote Aggregator
Simple majority voting among validators
"""

from typing import List, Dict, Any
from collections import Counter
from .base import BaseAggregator, AggregationResult


class MajorityVoteAggregator(BaseAggregator):
    """Simple majority vote aggregation"""
    
    def aggregate(self, validator_results: List[Dict[str, Any]]) -> AggregationResult:
        """
        Aggregate votes using simple majority
        
        Args:
            validator_results: List of validator results
            
        Returns:
            AggregationResult with majority verdict
        """
        if not validator_results:
            return AggregationResult(
                verdict="UNCERTAIN",
                confidence=0.0,
                consensus_score=0.0,
                individual_votes=[],
                metadata={'reason': 'No validators'}
            )
        
        # Count verdicts
        verdicts = [r['verdict'] for r in validator_results]
        verdict_counts = Counter(verdicts)
        
        # Get majority verdict
        majority_verdict = verdict_counts.most_common(1)[0][0]
        majority_count = verdict_counts[majority_verdict]
        total_votes = len(verdicts)
        
        # Calculate consensus score (proportion agreeing with majority)
        consensus_score = majority_count / total_votes
        
        # Calculate average confidence of majority voters
        majority_confidences = [
            r['confidence'] for r in validator_results 
            if r['verdict'] == majority_verdict
        ]
        avg_confidence = sum(majority_confidences) / len(majority_confidences)
        
        return AggregationResult(
            verdict=majority_verdict,
            confidence=avg_confidence,
            consensus_score=consensus_score,
            individual_votes=validator_results,
            metadata={
                'majority_count': majority_count,
                'total_votes': total_votes,
                'vote_distribution': dict(verdict_counts)
            }
        )
