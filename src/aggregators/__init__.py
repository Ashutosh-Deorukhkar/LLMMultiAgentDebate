"""
Vote Aggregation Strategies
Methods for combining validator votes
"""

from .base import BaseAggregator
from .majority_vote import MajorityVoteAggregator
from .weighted_vote import WeightedVoteAggregator

__all__ = ['BaseAggregator', 'MajorityVoteAggregator', 'WeightedVoteAggregator']
