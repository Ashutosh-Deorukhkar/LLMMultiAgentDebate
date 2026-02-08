"""
Base Aggregator
Abstract base class for vote aggregation strategies
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from dataclasses import dataclass


@dataclass
class AggregationResult:
    """Result of vote aggregation"""
    verdict: str  # CORRECT, INCORRECT, UNCERTAIN
    confidence: float  # 0.0 to 1.0
    consensus_score: float  # 0.0 to 1.0
    individual_votes: List[Dict[str, Any]]
    metadata: Dict[str, Any] = None


class BaseAggregator(ABC):
    """Abstract base class for vote aggregation"""
    
    @abstractmethod
    def aggregate(self, validator_results: List[Dict[str, Any]]) -> AggregationResult:
        """
        Aggregate validator votes
        
        Args:
            validator_results: List of validator results, each containing:
                - verdict: str (CORRECT, INCORRECT, UNCERTAIN)
                - confidence: float
                - rationale: str
                - model: str
                
        Returns:
            AggregationResult with final verdict and metadata
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
