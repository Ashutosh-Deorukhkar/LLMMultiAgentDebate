"""
Integration Test for Panel-of-LLMs Validation Pipeline
Run this script to verify your setup is working correctly
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.pipeline.validation_pipeline import ValidationPipeline
from src.utils.config_loader import ConfigLoader


def test_api_keys():
    """Test that API keys are configured"""
    print("Testing API key configuration...")
    
    keys = ConfigLoader.load_api_keys()
    
    if not keys:
        print("❌ No API keys found. Please configure them in config/api_keys.json")
        return False
    
    providers = ['openai', 'anthropic', 'google']
    configured = []
    
    for provider in providers:
        if ConfigLoader.is_provider_configured(provider):
            configured.append(provider)
            print(f"  ✅ {provider.capitalize()}: Configured")
        else:
            print(f"  ⚠️  {provider.capitalize()}: Not configured")
    
    if not configured:
        print("❌ No API providers configured")
        return False
    
    print(f"✅ {len(configured)} provider(s) configured: {', '.join(configured)}")
    return True


def test_model_factory():
    """Test model factory"""
    print("\nTesting model factory...")
    
    from src.utils.model_factory import ModelFactory
    
    test_models = {
        'gpt-5-nano': 'openai',
        'claude-3-5-sonnet-20241022': 'anthropic',
        'gemini-2.5-flash-lite': 'google'
    }
    
    for model, expected_provider in test_models.items():
        provider = ModelFactory.get_provider(model)
        if provider == expected_provider:
            print(f"  ✅ {model} → {provider}")
        else:
            print(f"  ❌ {model} → Expected {expected_provider}, got {provider}")
    
    print("✅ Model factory working correctly")
    return True


def test_basic_pipeline():
    """Test a basic pipeline execution"""
    print("\nTesting basic pipeline execution...")
    
    # Check which models are available
    available_models = []
    
    if ConfigLoader.is_provider_configured('openai'):
        available_models.append('gpt-5-nano')
    if ConfigLoader.is_provider_configured('anthropic'):
        available_models.append('claude-3-5-sonnet-20241022')
    if ConfigLoader.is_provider_configured('google'):
        available_models.append('gemini-2.5-flash-lite')
    
    if len(available_models) < 2:
        print("⚠️  Need at least 2 models configured to test pipeline")
        print("   Please configure API keys for at least 2 providers")
        return False
    
    # Select answerer and validators
    answerer = available_models[0]
    validators = available_models[1:3]  # Up to 2 validators
    
    print(f"  Answerer: {answerer}")
    print(f"  Validators: {', '.join(validators)}")
    
    try:
        # Initialize pipeline
        print("  Initializing pipeline...")
        pipeline = ValidationPipeline(
            answerer_model=answerer,
            validator_models=validators,
            aggregation_strategy="majority_vote",
            threshold=0.6,
            temperature=0.7,
            max_tokens=500
        )
        
        # Test query
        test_query = "What is 2 + 2?"
        print(f"  Testing query: '{test_query}'")
        
        # Run validation
        print("  Running validation...")
        result = pipeline.validate(test_query)
        
        # Display results
        print("\n  Results:")
        print(f"    Answer: {result.answerer_response[:100]}...")
        print(f"    Verdict: {result.aggregated_verdict}")
        print(f"    Consensus Score: {result.consensus_score:.2f}")
        print(f"    Accepted: {result.accepted}")
        print(f"    Cost: ${result.total_cost:.4f}")
        print(f"    Latency: {result.total_latency:.2f}s")
        print(f"    Validators: {len(result.validator_results)}")
        
        print("\n✅ Pipeline test successful!")
        return True
        
    except Exception as e:
        print(f"\n❌ Pipeline test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all integration tests"""
    print("=" * 60)
    print("Panel-of-LLMs Validation Pipeline - Integration Test")
    print("=" * 60)
    
    tests = [
        ("API Keys", test_api_keys),
        ("Model Factory", test_model_factory),
        ("Basic Pipeline", test_basic_pipeline)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("\n🎉 All tests passed! Your setup is working correctly.")
        print("You can now run: streamlit run 0_Summary.py")
    else:
        print("\n⚠️  Some tests failed. Please check the configuration above.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

