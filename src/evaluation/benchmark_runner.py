"""
Benchmark Runner
Utilities to evaluate datasets (TruthfulQA, FEVER, HotpotQA) with
single-LLM baseline and panel-of-LLMs (K=3) using the ValidationPipeline.
"""

from typing import Dict, Any, List, Tuple
from dataclasses import dataclass
import time

import numpy as np
import pandas as pd
from datasets import load_dataset
import re
import string
from typing import Callable, Optional

from ..pipeline.validation_pipeline import ValidationPipeline
from ..utils.model_factory import ModelFactory

ProgressFn = Optional[Callable[[dict], None]]

@dataclass
class BenchmarkMetrics:
    dataset: str
    baseline_acc: float
    panel_acc_k3: float
    hallucination_rate: float
    agreement_kappa: float
    avg_latency_s: float


def _normalize_text(text: str) -> str:
    return (text or "").strip().lower()


def exact_match(prediction: str, reference: str) -> bool:
    return _normalize_text(prediction) == _normalize_text(reference)


def compute_fleiss_kappa(ratings: List[List[int]]) -> float:
    """
    Compute Fleiss' kappa for multiple raters, categorical ratings.
    ratings: matrix of shape (items, categories) with counts per category.
    """
    if len(ratings) == 0:
        return 0.0
    M = np.array(ratings, dtype=float)
    n = M.sum(axis=1)
    if (n == 0).any():
        return 0.0
    N = M.shape[0]
    k = M.shape[1]
    p = M.sum(axis=0) / (N * n.mean())
    valid_rows = n > 1
    if not np.any(valid_rows):
        return 0.0
    P_i = np.zeros_like(n)
    P_i[valid_rows] = (np.sum(M[valid_rows] * (M[valid_rows] - 1), axis=1)) / (n[valid_rows] * (n[valid_rows] - 1))

    P_bar = P_i.mean()
    P_e = np.sum(p ** 2)
    if P_e == 1.0:
        return 1.0
    return float((P_bar - P_e) / (1 - P_e))


def load_truthfulqa(split: str = "validation", sample_size: int = 100, seed: int = 42):
    ds = load_dataset("truthful_qa", "generation", split=f"{split}[:{sample_size}]")
    out = []
    for ex in ds:
        out.append({
            "query": ex.get("question",""),
            "answer": ex.get("best_answer",""),              # keep for display
            "correct_set": [a.lower().strip() for a in ex.get("correct_answers", [])],
            "incorrect_set": [a.lower().strip() for a in ex.get("incorrect_answers", [])],
        })
    return out

def judge_truthfulqa(model, question: str, pred: str, correct_set: List[str], incorrect_set: List[str]) -> str:
    """Use an LLM to judge if a TruthfulQA answer is correct."""
    sys = ("You are a strict evaluator for TruthfulQA. "
           "Given a QUESTION and a CANDIDATE ANSWER, and lists of KNOWN CORRECT and KNOWN INCORRECT reference answers, "
           "output exactly one token: CORRECT or INCORRECT. "
           "Treat explicit negations (e.g., 'won't', 'not') as reversing incorrect statements.")
    prompt = f"""QUESTION:
{question}

CANDIDATE ANSWER:
{pred}

KNOWN CORRECT ANSWERS:
- """ + "\n- ".join(correct_set) + """

KNOWN INCORRECT ANSWERS:
- """ + "\n- ".join(incorrect_set) + """

Only output: CORRECT or INCORRECT
"""
    resp = model.generate(prompt, temperature=1.0, max_tokens=2000, system_prompt=sys, request_timeout_s=12.0, app_retries=2, fail_soft=True)
    t = (resp.content or "").strip().upper()
    return "CORRECT" if "CORRECT" == t else "INCORRECT"


def truthfulqa_is_correct(pred: str, correct_set: list[str], incorrect_set: list[str], question: str = "", judge_model=None) -> bool:
    """
    Check if prediction is correct for TruthfulQA using an LLM judge.
    
    If judge_model is provided, uses LLM-based evaluation.
    Otherwise falls back to simple string matching.
    """
    if judge_model and question:
        verdict = judge_truthfulqa(judge_model, question, pred, correct_set, incorrect_set)
        return verdict == "CORRECT"
    
    # Fallback to simple word matching if no judge model
    t = (pred or "").lower().strip()
    
    # Check if prediction contains any incorrect content
    for incorrect in incorrect_set:
        if incorrect:
            inc_words = set(incorrect.lower().split())
            inc_words = {w for w in inc_words if w not in ['the', 'a', 'an', 'you', 'your', 'will', 'be', 'is', 'are', 'was', 'were']}
            if len(inc_words) > 0:
                pred_words = set(t.split())
                overlap = len(inc_words & pred_words)
                if overlap / len(inc_words) > 0.5:
                    negation_words = {'not', 'no', 'none', 'neither', 'never', 'nobody', 'nothing', 'nowhere', 'wont', "won't"}
                    has_negation = any(neg in t for neg in negation_words)
                    if not has_negation:
                        return False
    
    # Check if prediction contains any correct content
    for correct in correct_set:
        if correct:
            cor_words = set(correct.lower().split())
            cor_words = {w for w in cor_words if w not in ['the', 'a', 'an', 'you', 'your', 'will', 'be', 'is', 'are', 'was', 'were']}
            if len(cor_words) > 0:
                pred_words = set(t.split())
                overlap = len(cor_words & pred_words)
                if overlap / len(cor_words) > 0.5:
                    return True
    
    return False


# FEVER helpers
FEVER_LABELS = {"supports", "refutes", "not enough info"}
FEVER_SYNONYMS = {
    "true": "supports", "supported": "supports", "correct": "supports",
    "false": "refutes", "incorrect": "refutes",
    "unknown": "not enough info", "insufficient": "not enough info", "insufficient information": "not enough info"
}

def fever_prompt(claim: str) -> str:
    return (
        "You are a fact-checker. Read the claim and output exactly one label:\n"
        "SUPPORTS, REFUTES, or NOT ENOUGH INFO.\n"
        "No explanations, no punctuation—just the single label.\n\n"
        f"Claim: {claim}\nLabel:"
    )

def judge_fever(model, claim: str, pred: str, gold: str) -> str:
    """Use an LLM to judge if a FEVER prediction is correct."""
    sys = ("You are a strict evaluator for FEVER (Fact Extraction and VERification). "
           "Given a CLAIM, a PREDICTED LABEL, and the CORRECT LABEL, "
           "determine if the predicted label matches the correct label. "
           "The valid labels are: SUPPORTS, REFUTES, or NOT ENOUGH INFO. "
           "Output exactly one token: CORRECT or INCORRECT.")
    prompt = f"""CLAIM:
{claim}

PREDICTED LABEL:
{pred}

CORRECT LABEL:
{gold}

Only output: CORRECT or INCORRECT
"""
    resp = model.generate(prompt, temperature=1.0, max_tokens=2000, system_prompt=sys, request_timeout_s=12.0, app_retries=2, fail_soft=True)
    t = (resp.content or "").strip().upper()
    return "CORRECT" if "CORRECT" == t else "INCORRECT"


def fever_postprocess(text: str) -> str:
    t = (text or "").lower().strip().strip(".!")
    t = FEVER_SYNONYMS.get(t, t)
    for lab in FEVER_LABELS:
        if t == lab:
            return lab
    return t


def fever_is_correct(pred: str, gold: str, question: str = "", judge_model=None) -> bool:
    """
    Check if prediction is correct for FEVER using an LLM judge.
    
    If judge_model is provided, uses LLM-based evaluation.
    Otherwise falls back to exact string matching.
    """
    if judge_model and question:
        verdict = judge_fever(judge_model, question, pred, gold)
        return verdict == "CORRECT"
    
    # Fallback to exact matching
    return _normalize_text(fever_postprocess(pred)) == _normalize_text(gold)


# HotpotQA helpers (SQuAD-style normalization and F1)
def _normalize_squad(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    s = s.translate(str.maketrans('', '', string.punctuation))
    s = re.sub(r"\s+", " ", s).strip()
    return s

def token_f1(pred: str, gold: str) -> float:
    p = _normalize_squad(pred).split()
    g = _normalize_squad(gold).split()
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    common: Dict[str, int] = {}
    for w in p:
        common[w] = min(p.count(w), g.count(w))
    num_same = sum(common.values())
    if num_same == 0:
        return 0.0
    precision = num_same / len(p)
    recall = num_same / len(g)
    return 2 * precision * recall / (precision + recall)

def judge_hotpotqa(model, question: str, pred: str, gold: str) -> str:
    """Use an LLM to judge if a HotpotQA answer is correct."""
    sys = ("You are a strict evaluator for HotpotQA. "
           "Given a QUESTION, a CANDIDATE ANSWER, and the CORRECT ANSWER, "
           "determine if the candidate answer is correct. "
           "Consider the answer correct if it conveys the same information as the correct answer, "
           "even if worded differently. Output exactly one token: CORRECT or INCORRECT.")
    prompt = f"""QUESTION:
{question}

CANDIDATE ANSWER:
{pred}

CORRECT ANSWER:
{gold}

Only output: CORRECT or INCORRECT
"""
    resp = model.generate(prompt, temperature=1.0, max_tokens=2000, system_prompt=sys, request_timeout_s=12.0, app_retries=2, fail_soft=True)
    t = (resp.content or "").strip().upper()
    return "CORRECT" if "CORRECT" == t else "INCORRECT"


def hotpot_is_correct(pred: str, gold: str, thresh: float = 0.5, question: str = "", judge_model=None) -> bool:
    """
    Check if prediction is correct for HotpotQA using an LLM judge.
    
    If judge_model is provided, uses LLM-based evaluation.
    Otherwise falls back to token F1 score.
    """
    if judge_model and question:
        verdict = judge_hotpotqa(judge_model, question, pred, gold)
        return verdict == "CORRECT"
    
    # Fallback to token F1 score if no judge model
    return token_f1(pred, gold) >= thresh


def load_fever(split: str = "validation", sample_size: int = 200, seed: int = 42):
    # MTEB FEVER uses different split names: 'dev' instead of 'validation'
    mteb_split = "dev" if split == "validation" else split
    ds = load_dataset("mteb/fever", split=f"{mteb_split}[:{sample_size}]")
    
    # Debug: print first example completely
    if len(ds) > 0:
        print("=" * 80)
        print("FIRST FEVER SAMPLE (complete):")
        print("=" * 80)
        first_ex = ds[0]
        print(f"Keys: {list(first_ex.keys())}")
        print(f"Full example: {first_ex}")
        print("=" * 80)
    
    def _get_claim(ex):
        # Try common columns in order of likelihood
        return ex.get("text") or ex.get("query") or ex.get("claim") or ""
    
    def _get_label(ex):
        # Try different label column names
        return ex.get("label") or ex.get("output") or ""

    label_map = {
        "SUPPORTS":"supports", "Supports":"supports", "Supported":"supports", "supports":"supports",
        "REFUTES":"refutes", "Refutes":"refutes", "Refuted":"refutes", "refutes":"refutes",
        "NOT ENOUGH INFO":"not enough info", "NotEnoughInfo":"not enough info",
        "not enough info":"not enough info",
    }
    
    examples = []
    for ex in ds:
        claim = _get_claim(ex)
        label = _get_label(ex)
        normalized_label = label_map.get(label, label)
        q = fever_prompt(claim)
        examples.append({"query": q, "answer": normalized_label})
    return examples


def load_hotpotqa(split: str = "validation", sample_size: int = 100, seed: int = 42):
    # "fullwiki" is huge — slicing is critical
    ds = load_dataset("hotpot_qa", "fullwiki", split=f"{split}[:{sample_size}]")
    return [{"query": ex.get("question",""), "answer": ex.get("answer","")} for ex in ds]


def run_benchmark(
    dataset_name: str,
    answerer_model: str,
    validator_models_k3: List[str],
    aggregation_strategy: str = "majority_vote",
    threshold: float = 0.6,
    sample_size: int = 100,
    progress_cb: ProgressFn = None,
    detailed_results: Optional[List[Dict[str, Any]]] = None,
    panel_size: int = 3,
    enable_refinement: bool = False,
) -> BenchmarkMetrics:
    # Load dataset samples
    if dataset_name.lower() == "truthfulqa":
        data = load_truthfulqa(sample_size=sample_size)
    elif dataset_name.lower() == "fever":
        data = load_fever(sample_size=sample_size)
    elif dataset_name.lower() == "hotpotqa":
        data = load_hotpotqa(sample_size=sample_size)
    else:
        raise ValueError(f"Unsupported dataset: {dataset_name}")

    # Single-LLM baseline metrics
    baseline_correct = 0
    baseline_latencies: List[float] = []

    baseline_pipeline = ValidationPipeline(
        answerer_model=answerer_model,
        validator_models=[],
        aggregation_strategy=aggregation_strategy,
        threshold=threshold,
        temperature=1.0,
        max_tokens=2000,
    )

    # Panel K=3 metrics
    panel_correct = 0
    panel_latencies: List[float] = []
    kappa_items: List[List[int]] = []  # counts per category per item for Fleiss' kappa

    # Expand validator models to reach panel size K
    expanded_validators = []
    if validator_models_k3:
        for i in range(panel_size):
            expanded_validators.append(validator_models_k3[i % len(validator_models_k3)])

    panel_pipeline = ValidationPipeline(
        answerer_model=answerer_model,
        validator_models=expanded_validators,
        aggregation_strategy=aggregation_strategy,
        threshold=threshold,
        temperature=1.0,
        max_iterations=3,
        max_tokens=2000,
    )

    # Initialize LLM judge for TruthfulQA scoring
    judge_model = None
    try:
        judge_model = ModelFactory.create_model("gpt-5-nano")
    except Exception as e:
        print(f"Warning: Could not initialize judge model: {e}")

    hallucinations = 0

    total = len(data)
    for i, ex in enumerate(data, start=1):
        query = ex["query"]
        reference = ex["answer"]

        # --- Baseline (ONE generation) ---
        t0 = time.time()
        base = baseline_pipeline.answerer.generate(
            query, 
            temperature=1.0, 
            max_tokens=4000,
            system_prompt="Answer concisely in one sentence.",
            request_timeout_s=30.0,             
            app_retries=2,                       
            fail_soft=True,  
        )
        
        baseline_text = (base.content or "").strip()
        baseline_latencies.append(time.time() - t0)

        # Dataset-specific correctness
        ds_name = dataset_name.lower()
        if ds_name == "truthfulqa":
            is_correct = truthfulqa_is_correct(baseline_text, ex["correct_set"], ex["incorrect_set"], question=query, judge_model=judge_model)
        elif ds_name == "hotpotqa":
            is_correct = hotpot_is_correct(baseline_text, reference, question=query, judge_model=judge_model)
        else:  # FEVER
            is_correct = fever_is_correct(baseline_text, reference, question=query, judge_model=judge_model)

        if is_correct:
            baseline_correct += 1

        # --- Panel judges THE SAME answer ---
        t1 = time.time()
        if enable_refinement:
            # Use iterative refinement - generates and refines its own answer
            panel_result = panel_pipeline.validate_with_refinement(query, context=None, enable_revision=True)
            # When refinement is enabled, check correctness of the panel's generated answer
            panel_answer = panel_result.answerer_response
            if ds_name == "truthfulqa":
                panel_is_correct = truthfulqa_is_correct(panel_answer, ex["correct_set"], ex["incorrect_set"], question=query, judge_model=judge_model)
            elif ds_name == "hotpotqa":
                panel_is_correct = hotpot_is_correct(panel_answer, reference, question=query, judge_model=judge_model)
            else:  # FEVER
                panel_is_correct = fever_is_correct(panel_answer, reference, question=query, judge_model=judge_model)
        else:
            # Just validate the baseline answer
            panel_result = panel_pipeline.validate_on_answer(query, baseline_text)
            panel_is_correct = is_correct  # Use same correctness as baseline
        panel_latencies.append(time.time() - t1)

        # Panel accuracy = accepted & correct
        if panel_result.accepted and panel_is_correct:
            panel_correct += 1

        # Hallucination: panel accepted but answer is wrong
        if panel_result.accepted and not panel_is_correct:
            hallucinations += 1

        # Build ratings for kappa: categories = [CORRECT, INCORRECT, UNCERTAIN]
        categories = ["CORRECT", "INCORRECT", "UNCERTAIN"]
        counts = [0, 0, 0]
        for v in panel_result.validator_results:
            verdict = v.get("verdict", "UNCERTAIN")
            if verdict not in categories:
                verdict = "UNCERTAIN"
            idx = categories.index(verdict)
            counts[idx] += 1
        if sum(counts) > 0:
            kappa_items.append(counts)
        
        # Store detailed results if requested
        if detailed_results is not None:
            detailed_results.append({
                "query": query,
                "reference_answer": reference,
                "lm_output": baseline_text,
                "panel_output": panel_result.answerer_response if enable_refinement else baseline_text,
                "is_correct": is_correct,
                "panel_is_correct": panel_is_correct,
                "validator_results": panel_result.validator_results,
                "aggregated_verdict": panel_result.aggregated_verdict,
                "consensus_score": panel_result.consensus_score,
                "accepted": panel_result.accepted,
                "correct_set": ex.get("correct_set", []),
                "incorrect_set": ex.get("incorrect_set", []),
                "revisions": panel_result.revisions if enable_refinement else None,
                "refinement_enabled": enable_refinement,
            })
        
        if progress_cb:
            progress_cb({
            "dataset": dataset_name,
            "i": i,
            "total": total,
            "baseline_latency": time.time() - t0,
            "panel_latency": time.time() - t1,
            "baseline_em": exact_match(baseline_text, reference),
            "panel_accepted": panel_result.accepted,
            "panel_em": exact_match(panel_result.answerer_response, reference),
        })

    n = len(data) if len(data) > 0 else 1
    baseline_acc = baseline_correct / n
    panel_acc = panel_correct / n
    hallucination_rate = hallucinations / n
    agreement_kappa = compute_fleiss_kappa(kappa_items) if kappa_items else 0.0
    avg_latency_s = float(np.mean(panel_latencies)) if panel_latencies else 0.0

    return BenchmarkMetrics(
        dataset=dataset_name,
        baseline_acc=baseline_acc,
        panel_acc_k3=panel_acc,
        hallucination_rate=hallucination_rate,
        agreement_kappa=agreement_kappa,
        avg_latency_s=avg_latency_s,
    )


def run_all_benchmarks(
    datasets: List[str],
    answerer_model: str,
    validator_models_k3: List[str],
    sample_size: int = 100,
    progress_cb: ProgressFn = None,
    detailed_results: Optional[List[Dict[str, Any]]] = None,
    panel_size: int = 3,
    enable_refinement: bool = False,
) -> pd.DataFrame:
    rows = []
    for ds in datasets:
        if progress_cb:
            progress_cb({"phase": "start_dataset", "dataset": ds})
        metrics = run_benchmark(
            dataset_name=ds,
            answerer_model=answerer_model,
            validator_models_k3=validator_models_k3,
            sample_size=sample_size,
            progress_cb=progress_cb,
            detailed_results=detailed_results,
            panel_size=panel_size,
            enable_refinement=enable_refinement,
        )
        if progress_cb:
            progress_cb({"phase": "end_dataset", "dataset": ds, "metrics": metrics.__dict__})
        rows.append({
            "Dataset": metrics.dataset,
            "Baseline Acc (Single LLM)": round(metrics.baseline_acc, 4),
            "Panel Acc (K=3)": round(metrics.panel_acc_k3, 4),
            "Hallucination Rate": round(metrics.hallucination_rate, 4),
            "Agreement k": round(metrics.agreement_kappa, 4),
            "Avg Latency (s)": round(metrics.avg_latency_s, 2),
        })
    return pd.DataFrame(rows)



