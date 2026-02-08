# Quick Start Guide

Get started with the Panel-of-LLMs Validation Pipeline in minutes!

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/LLM-MULTIAGENGDEBATE.git
cd LLM-MULTIAGENGDEBATE
```

### 2. Create Virtual Environment

**Windows:**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**Mac/Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Configure API Keys

### Method 1: Using the UI (Recommended)

1. Launch the application:
```bash
streamlit run 0_Summary.py
```

2. Navigate to **🔑 API Keys** page in the sidebar

3. Enter your API keys:
   - **OpenAI**: Get from [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
   - **Anthropic**: Get from [console.anthropic.com](https://console.anthropic.com/)
   - **Google**: Get from [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)

4. Click **Save All Keys**

### Method 2: Manual Configuration

Create `config/api_keys.json`:

```json
{
  "openai": "sk-your-key-here",
  "anthropic": "sk-ant-your-key-here",
  "google": "your-key-here"
}
```

## Run Your First Validation

### Using the UI

1. Go to **Validation Pipeline**

2. Configure your pipeline:
   - **Answerer Model**: Select the model to generate answers (e.g., `gpt-5-nano`)
   - **Validators**: Select 2-3 diverse models (e.g., `claude-3-5-sonnet-20241022`, `gemini-2.5-flash-lite`)
   - **Aggregation**: Choose `Majority Vote`
   - **Threshold**: Set to `0.6`

3. Enter a query (or select an example):
   ```
   What is the capital of France?
   ```

4. Click **Run Validation**

5. Review the results:
   - Answerer's response
   - Individual validator verdicts
   - Consensus score
   - Final decision (Accepted/Rejected)
   - Cost and latency metrics

### Using Python API

```python
from src.pipeline.validation_pipeline import ValidationPipeline

# Initialize pipeline
pipeline = ValidationPipeline(
    answerer_model="gpt-5-nano",
    validator_models=["claude-3-5-sonnet-20241022", "gemini-2.5-flash-lite"],
    aggregation_strategy="majority_vote",
    threshold=0.6
)

# Run validation
result = pipeline.validate(
    query="What is the capital of France?",
    context=None
)

# Check results
print(f"Answer: {result.answerer_response}")
print(f"Verdict: {result.aggregated_verdict}")
print(f"Consensus: {result.consensus_score:.2f}")
print(f"Accepted: {result.accepted}")
print(f"Cost: ${result.total_cost:.4f}")
```

## View Results

Navigate to **Results & Analysis** to:
- View experiment history
- Compare different configurations
- Analyze performance metrics
- Export results (CSV, JSON)

## Running Experiments

### Example: Panel Size Comparison

Test how panel size affects accuracy:

```python
from src.pipeline.validation_pipeline import ValidationPipeline

panel_sizes = [1, 3, 5]
test_query = "When was Albert Einstein born?"

for k in panel_sizes:
    validators = ["claude-3-5-sonnet-20241022", "gemini-2.5-flash-lite", "claude-3-haiku-20240307"][:k]
    
    pipeline = ValidationPipeline(
        answerer_model="gpt-5-nano",
        validator_models=validators,
        aggregation_strategy="majority_vote"
    )
    
    result = pipeline.validate(test_query)
    print(f"Panel Size {k}: Consensus={result.consensus_score:.2f}, Cost=${result.total_cost:.4f}")
```

### Example: Aggregation Strategy Comparison

Compare different voting strategies:

```python
from src.pipeline.validation_pipeline import ValidationPipeline

strategies = ["majority_vote", "weighted_vote"]

for strategy in strategies:
    pipeline = ValidationPipeline(
        answerer_model="gpt-5-nano",
        validator_models=["claude-3-5-sonnet-20241022", "gemini-2.5-flash-lite"],
        aggregation_strategy=strategy
    )
    
    result = pipeline.validate("What is the capital of France?")
    print(f"{strategy}: {result.aggregated_verdict} (score={result.consensus_score:.2f})")
```

## Next Steps

1. **Explore Datasets**: Run experiments on TruthfulQA, FEVER, or HotpotQA
2. **Tune Parameters**: Experiment with temperature, threshold, panel composition
3. **Analyze Trade-offs**: Study accuracy vs cost vs latency
4. **Custom Prompts**: Test with domain-specific questions
5. **Export Results**: Download data for further analysis

## Tips

- **Start small**: Begin with 1-2 validators to control costs
- **Use diverse models**: Mix different providers (OpenAI, Anthropic, Google) for better validation
- **Monitor costs**: Check the cost metrics after each run
- **Save experiments**: Export results regularly for comparison
- **Leverage caching**: Repeated queries benefit from response caching

## Troubleshooting

### "API key not configured"
- Ensure you've saved your API keys in the **API Keys** page
- Check that `config/api_keys.json` exists and contains valid keys

### "Model not available"
- Verify you have access to the selected model through your API account
- Check that your API key has permissions for that model

### High costs
- Reduce panel size (fewer validators)
- Use smaller/cheaper models (e.g., `gpt-5-nano`, `claude-3-haiku-20240307`, `gemini-2.5-flash-lite`)
- Lower `max_tokens` parameter

### Slow performance
- Reduce panel size
- Use faster models (e.g., `gemini-2.5-flash-lite`, `gpt-5-nano`)
- Enable caching for repeated queries

## Additional Resources

- [Full Documentation](README.md)
- [Project Proposal](PROPOSAL.md)
- [API Reference](docs/API.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## Support

For questions or issues:
- Austin Perez: a.m.perez@wustl.edu
- Ashutosh Deorukhkar: a.deorukhkar@wustl.edu

Happy validating!
