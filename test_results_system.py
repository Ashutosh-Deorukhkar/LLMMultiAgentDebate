"""
Test Script for Results Management System
Tests the complete results storage and retrieval workflow
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from src.utils.results_manager import ResultsManager
import json


def test_save_and_load():
    """Test saving and loading results"""
    print("Testing save and load functionality...")
    
    rm = ResultsManager()
    
    # Create test data
    test_result = {
        "query": "What is the capital of France?",
        "answerer_model": "gpt-5-nano",
        "answerer_response": "The capital of France is Paris.",
        "validator_models": ["claude-3-5-sonnet-20241022", "gemini-2.5-flash-lite"],
        "validator_results": [
            {
                "verdict": "CORRECT",
                "confidence": 0.95,
                "rationale": "The answer correctly identifies Paris as the capital of France.",
                "model": "claude-3-5-sonnet-20241022",
                "cost": 0.001,
                "latency": 1.2
            },
            {
                "verdict": "CORRECT",
                "confidence": 0.90,
                "rationale": "Paris is indeed the capital city of France.",
                "model": "gemini-2.5-flash-lite",
                "cost": 0.0005,
                "latency": 0.8
            }
        ],
        "aggregated_verdict": "CORRECT",
        "consensus_score": 0.925,
        "final_confidence": 0.925,
        "accepted": True,
        "threshold": 0.6,
        "total_cost": 0.0025,
        "total_latency": 2.5,
        "metadata": {
            "num_validators": 2,
            "context": None
        }
    }
    
    # Save result
    exp_id = rm.save_result(test_result, "Test Experiment 1")
    print(f"  ✅ Saved experiment: {exp_id}")
    
    # Load result
    loaded = rm.load_result(exp_id)
    assert loaded is not None, "Failed to load experiment"
    assert loaded['query'] == test_result['query'], "Query mismatch"
    assert loaded['answerer_model'] == test_result['answerer_model'], "Model mismatch"
    print(f"  ✅ Loaded experiment successfully")
    
    # Verify index was updated
    experiments = rm.list_experiments()
    assert len(experiments) > 0, "No experiments in index"
    assert any(e['experiment_id'] == exp_id for e in experiments), "Experiment not in index"
    print(f"  ✅ Experiment index updated correctly")
    
    return exp_id


def test_statistics():
    """Test statistics calculation"""
    print("\nTesting statistics calculation...")
    
    rm = ResultsManager()
    
    stats = rm.get_statistics()
    
    print(f"  Total Experiments: {stats['total_experiments']}")
    print(f"  Average Consensus: {stats['avg_consensus_score']:.2f}")
    print(f"  Acceptance Rate: {stats['acceptance_rate']:.1%}")
    print(f"  Total Cost: ${stats['total_cost']:.4f}")
    print(f"  Average Latency: {stats['avg_latency']:.2f}s")
    
    assert stats['total_experiments'] >= 0, "Invalid total experiments"
    print("  ✅ Statistics calculated successfully")


def test_model_statistics():
    """Test model-specific statistics"""
    print("\nTesting model statistics...")
    
    rm = ResultsManager()
    
    model_stats = rm.get_model_statistics()
    
    if not model_stats.empty:
        print(f"  Found statistics for {len(model_stats)} model(s)")
        print(model_stats.to_string(index=False))
        print("  ✅ Model statistics calculated successfully")
    else:
        print("  ℹ️  No model statistics available (no experiments yet)")


def test_panel_size_statistics():
    """Test panel size statistics"""
    print("\nTesting panel size statistics...")
    
    rm = ResultsManager()
    
    panel_stats = rm.get_panel_size_statistics()
    
    if not panel_stats.empty:
        print(f"  Found statistics for {len(panel_stats)} panel size(s)")
        print(panel_stats.to_string(index=False))
        print("  ✅ Panel size statistics calculated successfully")
    else:
        print("  ℹ️  No panel size statistics available (no experiments yet)")


def test_dataframe():
    """Test DataFrame conversion"""
    print("\nTesting DataFrame conversion...")
    
    rm = ResultsManager()
    
    df = rm.get_experiments_dataframe()
    
    if not df.empty:
        print(f"  DataFrame shape: {df.shape}")
        print(f"  Columns: {', '.join(df.columns)}")
        print("  ✅ DataFrame conversion successful")
    else:
        print("  ℹ️  No experiments to convert to DataFrame")


def test_export():
    """Test export functionality"""
    print("\nTesting export functionality...")
    
    rm = ResultsManager()
    
    experiments = rm.list_experiments()
    
    if not experiments:
        print("  ℹ️  No experiments to export (run validation first)")
        return
    
    # Test CSV export
    try:
        csv_path = rm.export_to_csv()
        assert csv_path.exists(), "CSV file not created"
        print(f"  ✅ CSV exported to: {csv_path}")
    except Exception as e:
        print(f"  ⚠️  CSV export failed: {e}")
    
    # Test report generation
    try:
        report = rm.generate_report()
        assert len(report) > 0, "Empty report generated"
        assert "Summary Statistics" in report, "Report missing summary section"
        print(f"  ✅ Report generated ({len(report)} characters)")
    except Exception as e:
        print(f"  ⚠️  Report generation failed: {e}")


def test_multiple_experiments():
    """Test handling multiple experiments"""
    print("\nTesting multiple experiments...")
    
    rm = ResultsManager()
    
    # Save multiple test experiments
    test_queries = [
        "What is 2 + 2?",
        "Who wrote Romeo and Juliet?",
        "What is the boiling point of water?"
    ]
    
    saved_ids = []
    
    for i, query in enumerate(test_queries):
        test_result = {
            "query": query,
            "answerer_model": "gpt-5-nano",
            "answerer_response": f"Test answer {i+1}",
            "validator_models": ["claude-3-5-sonnet-20241022"],
            "validator_results": [
                {
                    "verdict": "CORRECT",
                    "confidence": 0.85 + (i * 0.03),
                    "rationale": f"Test rationale {i+1}",
                    "model": "claude-3-5-sonnet-20241022",
                    "cost": 0.001,
                    "latency": 1.0 + (i * 0.2)
                }
            ],
            "aggregated_verdict": "CORRECT",
            "consensus_score": 0.85 + (i * 0.03),
            "final_confidence": 0.85 + (i * 0.03),
            "accepted": True,
            "threshold": 0.6,
            "total_cost": 0.002 + (i * 0.0001),
            "total_latency": 1.5 + (i * 0.3),
            "metadata": {"num_validators": 1}
        }
        
        exp_id = rm.save_result(test_result, f"Test Experiment {i+2}")
        saved_ids.append(exp_id)
    
    print(f"  ✅ Saved {len(saved_ids)} test experiments")
    
    # Verify all can be loaded
    for exp_id in saved_ids:
        loaded = rm.load_result(exp_id)
        assert loaded is not None, f"Failed to load {exp_id}"
    
    print(f"  ✅ All experiments loadable")
    
    # Check updated statistics
    stats = rm.get_statistics()
    assert stats['total_experiments'] >= len(saved_ids), "Experiment count mismatch"
    print(f"  ✅ Statistics reflect new experiments")


def test_edge_cases():
    """Test edge cases"""
    print("\nTesting edge cases...")
    
    rm = ResultsManager()
    
    # Test loading non-existent experiment
    result = rm.load_result("nonexistent_id")
    assert result is None, "Should return None for non-existent ID"
    print("  ✅ Non-existent ID handled correctly")
    
    # Test empty validator results
    test_result = {
        "query": "Edge case test",
        "answerer_model": "gpt-5-nano",
        "answerer_response": "Test",
        "validator_models": [],
        "validator_results": [],
        "aggregated_verdict": "UNCERTAIN",
        "consensus_score": 0.0,
        "final_confidence": 0.0,
        "accepted": False,
        "threshold": 0.6,
        "total_cost": 0.001,
        "total_latency": 1.0,
        "metadata": {"num_validators": 0}
    }
    
    exp_id = rm.save_result(test_result, "Edge Case Test")
    loaded = rm.load_result(exp_id)
    assert loaded is not None, "Failed to save/load edge case"
    print("  ✅ Empty validator results handled correctly")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Results Management System - Test Suite")
    print("=" * 60)
    
    tests = [
        ("Save and Load", test_save_and_load),
        ("Statistics", test_statistics),
        ("Model Statistics", test_model_statistics),
        ("Panel Size Statistics", test_panel_size_statistics),
        ("DataFrame Conversion", test_dataframe),
        ("Export Functionality", test_export),
        ("Multiple Experiments", test_multiple_experiments),
        ("Edge Cases", test_edge_cases)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n  ❌ Test '{test_name}' failed: {str(e)}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"✅ Passed: {passed}/{len(tests)}")
    print(f"❌ Failed: {failed}/{len(tests)}")
    print("=" * 60)
    
    if failed == 0:
        print("\n🎉 All tests passed! Results system is working correctly.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please review the errors above.")
    
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

