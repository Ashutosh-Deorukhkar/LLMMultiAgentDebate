# Checking the Checker: Reducing Hallucinations via a Panel-of-LLMs Inference Pipeline

**Course**: CSE 5610: Large Language Models  
**Instructor**: Professor Jiaxin Huang  
**Authors**: Austin Perez, Ashutosh Deorukhkar

## Project Overview

This project implements a panel-of-LLMs validation pipeline to reduce hallucinations at inference time. The system uses one LLM to answer queries and a panel of diverse LLMs to independently validate those answers, using inter-model agreement as a signal for factual accuracy.

## Features

- Multi-model support (OpenAI GPT-5-nano, Anthropic Claude 3.5, Google Gemini 2.5)
- Independent validation with configurable panel sizes
- Multiple aggregation strategies (majority vote, confidence-weighted)
- Evaluation on factuality benchmarks (TruthfulQA, FEVER, HotpotQA)
- Cost and latency tracking
- Secure API key management
- Interactive web interface

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/LLM-MULTIAGENGDEBATE.git
cd LLM-MULTIAGENGDEBATE
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

1. Launch the application:
```bash
streamlit run 0_Summary.py
```

2. Navigate to **API Keys** page and configure your API credentials
3. Go to **Validation Pipeline** to run experiments
4. Check **Results** for analysis and metrics

## Project Structure

```
LLM-MULTIAGENGDEBATE/
├── 0_Summary.py                 # Main Streamlit application
├── src/
│   ├── models/           # LLM interface implementations
│   ├── validators/       # Validation logic
│   ├── aggregators/      # Vote aggregation strategies
│   ├── pipeline/         # Main pipeline orchestration
│   └── utils/            # Helper functions
├── config/               # Configuration files (API keys, etc.)
├── data/                 # Datasets
├── results/              # Experiment results and logs
├── tests/                # Unit tests
└── requirements.txt      # Python dependencies
```

## Configuration

API keys are stored securely in `config/api_keys.json` (gitignored). Configure them through the UI or manually:

```json
{
  "openai": "sk-...",
  "anthropic": "sk-ant-...",
  "google": "..."
}
```

## Usage

### Running Experiments

```python
from src.pipeline.validation_pipeline import ValidationPipeline

pipeline = ValidationPipeline(
    answerer_model="gpt-5-nano",
    validator_models=["claude-3-5-sonnet-20241022", "gemini-2.5-flash-lite"],
    aggregation_strategy="majority_vote"
)

result = pipeline.validate(
    query="What is the capital of France?",
    context=None
)
```

## Datasets

- **TruthfulQA**: General knowledge misbeliefs
- **FEVER**: Claim verification
- **HotpotQA**: Multi-hop reasoning
- **GSM8K**: Math consistency

## Metrics

- Hallucination rate
- Accuracy / F1 score
- Risk@Coverage curves
- Cost per query
- Latency measurements
- Inter-rater agreement (Fleiss' κ)

## Timeline

- **9/20-9/26**: Pipeline implementation
- **9/27-10/03**: Initial experiments
- **10/04-10/10**: Full ablations
- **10/20**: Mid-term report
- **12/01**: Final presentation

## Contributing

This is an academic research project. For questions or collaboration, contact:
- Austin Perez: a.m.perez@wustl.edu
- Ashutosh Deorukhkar: a.deorukhkar@wustl.edu

## License

MIT License - See LICENSE file for details

## Citation

If you use this code in your research, please cite:

```bibtex
@misc{perez2025panelllms,
  title={Checking the Checker: Reducing Hallucinations via a Panel-of-LLMs Inference Pipeline},
  author={Perez, Austin and Deorukhkar, Ashutosh},
  year={2025},
  institution={Washington University in St. Louis}
}
```
