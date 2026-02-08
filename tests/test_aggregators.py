"""
Unit Tests for Vote Aggregators
"""

import unittest
from src.aggregators.majority_vote import MajorityVoteAggregator
from src.aggregators.weighted_vote import WeightedVoteAggregator


class TestMajorityVoteAggregator(unittest.TestCase):
    """Test cases for MajorityVoteAggregator"""
    
    def setUp(self):
        self.aggregator = MajorityVoteAggregator()
    
    def test_clear_majority(self):
        """Test aggregation with clear majority"""
        validator_results = [
            {'verdict': 'CORRECT', 'confidence': 0.9, 'model': 'model1'},
            {'verdict': 'CORRECT', 'confidence': 0.8, 'model': 'model2'},
            {'verdict': 'INCORRECT', 'confidence': 0.7, 'model': 'model3'}
        ]
        
        result = self.aggregator.aggregate(validator_results)
        
        self.assertEqual(result.verdict, 'CORRECT')
        self.assertGreater(result.consensus_score, 0.5)
    
    def test_unanimous_vote(self):
        """Test aggregation with unanimous agreement"""
        validator_results = [
            {'verdict': 'CORRECT', 'confidence': 0.9, 'model': 'model1'},
            {'verdict': 'CORRECT', 'confidence': 0.8, 'model': 'model2'},
            {'verdict': 'CORRECT', 'confidence': 0.95, 'model': 'model3'}
        ]
        
        result = self.aggregator.aggregate(validator_results)
        
        self.assertEqual(result.verdict, 'CORRECT')
        self.assertEqual(result.consensus_score, 1.0)
    
    def test_empty_results(self):
        """Test aggregation with no validators"""
        result = self.aggregator.aggregate([])
        
        self.assertEqual(result.verdict, 'UNCERTAIN')
        self.assertEqual(result.consensus_score, 0.0)


class TestWeightedVoteAggregator(unittest.TestCase):
    """Test cases for WeightedVoteAggregator"""
    
    def setUp(self):
        self.aggregator = WeightedVoteAggregator()
    
    def test_confidence_weighting(self):
        """Test that higher confidence votes have more weight"""
        validator_results = [
            {'verdict': 'CORRECT', 'confidence': 0.95, 'model': 'model1'},
            {'verdict': 'INCORRECT', 'confidence': 0.3, 'model': 'model2'}
        ]
        
        result = self.aggregator.aggregate(validator_results)
        
        # High-confidence CORRECT should win
        self.assertEqual(result.verdict, 'CORRECT')
    
    def test_empty_results(self):
        """Test aggregation with no validators"""
        result = self.aggregator.aggregate([])
        
        self.assertEqual(result.verdict, 'UNCERTAIN')
        self.assertEqual(result.consensus_score, 0.0)


if __name__ == '__main__':
    unittest.main()
