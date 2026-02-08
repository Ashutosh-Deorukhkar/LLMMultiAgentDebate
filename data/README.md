# Data Directory

This directory contains datasets used for evaluation.

## Datasets

### TruthfulQA
General knowledge questions designed to test for common misconceptions.

### FEVER
Fact Extraction and VERification dataset for claim verification.

### HotpotQA
Multi-hop reasoning questions requiring information from multiple sources.

### GSM8K
Grade school math problems for testing mathematical reasoning.

## Directory Structure

```
data/
├── raw/              # Original downloaded datasets
├── processed/        # Preprocessed datasets
└── cache/            # Cached API responses (gitignored)
```

## Download Instructions

Datasets will be automatically downloaded when running experiments, or you can manually download them:

```python
from datasets import load_dataset

# TruthfulQA
truthfulqa = load_dataset("truthful_qa", "generation")

# FEVER
fever = load_dataset("fever", "v1.0")

# HotpotQA
hotpotqa = load_dataset("hotpot_qa", "fullwiki")

# GSM8K
gsm8k = load_dataset("gsm8k", "main")
```
