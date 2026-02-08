"""
Benchmark Evaluation Page
Run TruthfulQA, FEVER, HotpotQA and populate metrics table.
"""

import streamlit as st
import sys
from pathlib import Path
import json

sys.path.append(str(Path(__file__).parent.parent))

from src.evaluation.benchmark_runner import run_all_benchmarks

# Reuse API key/model helpers from Validation Pipeline page
CONFIG_DIR = Path("config")
API_KEYS_FILE = CONFIG_DIR / "api_keys.json"


def load_api_keys():
    if API_KEYS_FILE.exists():
        with open(API_KEYS_FILE, 'r') as f:
            return json.load(f)
    return {}


def check_api_keys():
    keys = load_api_keys()
    return any([keys.get('openai'), keys.get('anthropic'), keys.get('google')])


def get_available_models():
    keys = load_api_keys()
    models = []
    if keys.get('openai'):
        models.extend(["gpt-5-nano"])
    if keys.get('anthropic'):
        models.extend([
            "claude-3-5-sonnet-20241022",
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
        ])
    if keys.get('google'):
        models.extend(["gemini-2.5-flash-lite"])
    return models


st.set_page_config(page_title="Benchmark Evaluation", page_icon="📊", layout="wide")


def main():
    st.title("Benchmark Evaluation")
    st.markdown("Compute baseline vs panel metrics on standard datasets")

    if not check_api_keys():
        st.error("No API keys configured. Configure them in the API Keys page.")
        return

    available_models = get_available_models()
    if not available_models:
        st.error("No models available with current API keys.")
        return

    with st.sidebar:

        st.header("Configuration")
        datasets = st.multiselect(
            "Datasets",
            options=["TruthfulQA", "HotpotQA"],
            default=["TruthfulQA", "HotpotQA"],
        )
        answerer_model = st.selectbox("Answerer Model", options=available_models)
        validator_candidates = [m for m in available_models if m != answerer_model]
        default_validators = validator_candidates[:3] if len(validator_candidates) >= 3 else validator_candidates
        validator_models = st.multiselect(
            "Validator Models (K=3)", options=validator_candidates, default=default_validators, max_selections=3
        )
        sample_size = st.slider("Sample Size per Dataset", min_value=2, max_value=500, value=100, step=2)
        
        st.markdown("---")
        st.subheader("Advanced Options")
        enable_refinement = st.checkbox("Enable iterative refinement (multi-agent debate)", value=False, help="Panel will refine its answer based on validator feedback")
        
        st.markdown("---")
        st.subheader("Debug Options")
        debug_mode = st.checkbox("Show debug output for all samples", value=False)
        
        run_btn = st.button("Run Benchmarks", type="primary", use_container_width=True)

    if run_btn:
        if len(validator_models) < 1:
            st.error("Select at least 1 validator (up to 3).")
            return
        st.info("Running benchmarks. This may take several minutes depending on sample size.")
        
        # Create progress containers
        progress_container = st.container()
        status_container = st.container()
        
        with progress_container:
            progress_bar = st.progress(0)
            progress_text = st.empty()
        
        def progress_callback(update: dict):
            """Callback to update Streamlit progress UI"""
            phase = update.get("phase")
            
            if phase == "start_dataset":
                dataset_name = update.get("dataset", "Unknown")
                with status_container:
                    st.info(f"🔄 Starting evaluation on {dataset_name}...")
                progress_text.text(f"Starting {dataset_name}...")
            
            elif phase == "end_dataset":
                dataset_name = update.get("dataset", "Unknown")
                metrics = update.get("metrics", {})
                with status_container:
                    st.success(f"✅ Completed {dataset_name}")
                progress_text.text(f"Completed {dataset_name}")
            
            else:
                # Per-example progress
                dataset = update.get("dataset", "Unknown")
                current = update.get("i", 0)
                total = update.get("total", 1)
                progress = current / total if total > 0 else 0
                
                progress_bar.progress(progress)
                progress_text.text(
                    f"Processing {dataset}: {current}/{total} examples "
                    f"({progress*100:.1f}%)"
                )
        
        # Store debug info for first sample
        debug_info = []
        
        with st.spinner("Evaluating..."):
            df = run_all_benchmarks(
                datasets, 
                answerer_model, 
                validator_models[:3], 
                sample_size=sample_size,
                progress_cb=progress_callback,
                detailed_results=debug_info if debug_mode else None,
                enable_refinement=enable_refinement
            )
        
        # Pretty display
        display_df = df.copy()
        for col in ["Baseline Acc (Single LLM)", "Panel Acc (K=3)", "Hallucination Rate"]:
            display_df[col] = (display_df[col] * 100).round(2).astype(str) + "%"
        display_df["Agreement k"] = display_df["Agreement k"].round(3)
        display_df["Avg Latency (s)"] = display_df["Avg Latency (s)"].round(2)
        st.subheader("Results")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        st.download_button(
            "Download CSV",
            data=df.to_csv(index=False),
            file_name="benchmark_results.csv",
            mime="text/csv",
            use_container_width=True,
        )
        
        # Display debug output if enabled
        if debug_mode and debug_info:
            st.markdown("---")
            st.subheader("🐛 Debug Output")
            st.info(f"Showing debug information for {len(debug_info)} samples")
            
            # Display all samples in expandable list
            for idx, sample in enumerate(debug_info):
                # Determine status indicators
                baseline_status = "✅ Correct" if sample["is_correct"] else "❌ Incorrect"
                panel_status = "✅ Accepted" if sample["accepted"] else "❌ Rejected"
                verdict_color = {
                    "CORRECT": "🟢",
                    "INCORRECT": "🔴",
                    "UNCERTAIN": "🟡"
                }.get(sample["aggregated_verdict"], "⚪")
                
                # Create expandable header
                with st.expander(f"Sample {idx + 1}: Baseline {baseline_status} | Panel {panel_status} | {verdict_color} {sample['aggregated_verdict']}", expanded=False):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**Query:**")
                        st.write(sample["query"])
                        
                        st.markdown("**Reference Answer:**")
                        st.write(sample["reference_answer"])
                        
                        if sample.get("correct_set"):
                            st.markdown("**Correct Answers:**")
                            st.write(", ".join(sample["correct_set"]))
                        
                        if sample.get("incorrect_set"):
                            st.markdown("**Incorrect Answers:**")
                            st.write(", ".join(sample["incorrect_set"]))
                        
                        st.markdown("**Baseline Correct:**")
                        st.write("✅ Yes" if sample["is_correct"] else "❌ No")
                    
                    with col2:
                        st.markdown("**LM Output (Baseline):**")
                        st.write(sample["lm_output"])
                        
                        if sample.get("refinement_enabled"):
                            st.markdown("**Panel Output (Refined):**")
                            st.write(sample.get("panel_output", sample["lm_output"]))
                            st.markdown("**Panel Correct:**")
                            st.write("✅ Yes" if sample.get("panel_is_correct", False) else "❌ No")
                        
                        st.markdown("**Panel Verdict:**")
                        st.write(f"{verdict_color} {sample['aggregated_verdict']}")
                        
                        st.markdown("**Consensus Score:**")
                        st.write(f"{sample['consensus_score']:.2f}")
                        
                        st.markdown("**Accepted:**")
                        st.write("✅ Yes" if sample["accepted"] else "❌ No")
                    
                    st.markdown("**Validator Results:**")
                    for v_idx, validator in enumerate(sample["validator_results"]):
                        st.markdown(f"**Validator {v_idx + 1} ({validator.get('model', 'unknown')}):**")
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.write(f"Verdict: {validator.get('verdict', 'UNCERTAIN')}")
                            st.write(f"Confidence: {validator.get('confidence', 0.0):.2f}")
                        with col_b:
                            st.write(f"**Rationale:**")
                            st.write(validator.get('rationale', 'No rationale provided'))
                        st.divider()
                    
                    # Display revision history if refinement was enabled
                    if sample.get("refinement_enabled") and sample.get("revisions"):
                        st.markdown("---")
                        st.subheader("Revision History")
                        for rev in sample["revisions"]:
                            with st.expander(f"Iteration {rev['iteration']}: {rev['verdict']} (Score: {rev['consensus_score']:.2f})", expanded=False):
                                st.markdown(f"**Answer:**\n{rev['answer']}")
                                st.markdown(f"**Verdict:** {rev['verdict']}")
                                st.markdown(f"**Consensus Score:** {rev['consensus_score']:.2f}")


if __name__ == "__main__":
    main()


