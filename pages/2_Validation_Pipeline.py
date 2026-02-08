"""
Validation Pipeline Interface
Run queries through the panel-of-LLMs validation system
"""

import streamlit as st
import json
from pathlib import Path
import time
import sys
sys.path.append(str(Path(__file__).parent.parent))

from src.pipeline.validation_pipeline import ValidationPipeline
from src.utils.results_manager import ResultsManager

# Page configuration
st.set_page_config(
    page_title="Validation Pipeline",
    page_icon="📋",
    layout="wide"
)

# Configuration directory
CONFIG_DIR = Path("config")
API_KEYS_FILE = CONFIG_DIR / "api_keys.json"

def load_api_keys():
    """Load API keys from configuration file"""
    if API_KEYS_FILE.exists():
        with open(API_KEYS_FILE, 'r') as f:
            return json.load(f)
    return {}

def check_api_keys():
    """Check if at least one API key is configured"""
    keys = load_api_keys()
    return any([keys.get('openai'), keys.get('anthropic'), keys.get('google')])

def get_available_models():
    """Get list of available models based on configured API keys"""
    keys = load_api_keys()
    models = []
    
    if keys.get('openai'):
        models.extend([
            "gpt-5-nano",
        ])
    
    if keys.get('anthropic'):
        models.extend([
            "claude-3-5-sonnet-20241022",
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307"
        ])
    
    if keys.get('google'):
        models.extend([
            "gemini-2.5-flash-lite"
        ])
    
    return models

def main():
    st.title("Validation Pipeline")
    st.markdown("Test queries through the panel-of-LLMs validation system")
    
    # Check if API keys are configured
    if not check_api_keys():
        st.error("ERROR: No API keys configured. Please configure at least one API key in the API Keys page.")
        if st.button("Go to API Keys Configuration"):
            st.switch_page("pages/1_API_Keys.py")
        return
    
    available_models = get_available_models()
    
    st.markdown("---")
    
    # Configuration sidebar
    with st.sidebar:
        st.header("Pipeline Configuration")
        
        st.subheader("1. Answerer Model")
        answerer_model = st.selectbox(
            "Select the model to generate initial answers",
            options=available_models,
            index=0 if available_models else None
        )
        
        st.markdown("---")
        st.subheader("2. Validator Panel")
        
        panel_size = st.slider(
            "Panel Size (K)",
            min_value=1,
            max_value=min(7, len(available_models)),
            value=3,
            help="Number of validator calls (models will be repeated to reach K)"
        )
        
        validator_models = st.multiselect(
            "Select validator models",
            options=[m for m in available_models if m != answerer_model],
            default=[m for m in available_models if m != answerer_model][:min(3, len(available_models))],
            help="Selected models will be repeated to reach panel size K"
        )
        
        st.markdown("---")
        st.subheader("3. Aggregation Strategy")
        
        aggregation_strategy = st.selectbox(
            "Vote aggregation method",
            options=[
                "Majority Vote",
                "Unanimous Agreement",
                "Confidence Weighted",
                "Reliability Weighted"
            ],
            index=0
        )
        
        threshold = st.slider(
            "Acceptance Threshold (τ)",
            min_value=0.0,
            max_value=1.0,
            value=0.6,
            step=0.05,
            help="Minimum confidence to accept answer"
        )
        
        st.markdown("---")
        st.subheader("4. Advanced Options")
        
        temperature = 1.0  # Fixed temperature
        
        max_tokens = st.number_input(
            "Max Tokens",
            min_value=100,
            max_value=4000,
            value=1000,
            step=100
        )
        
        include_rationale = st.checkbox("Include validator rationales", value=True)
        enable_revision = st.checkbox("Enable answer revision", value=False)
    
    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Query Input")
        
        # Example queries
        example_queries = {
            "Select an example...": "",
            "Capital of France": "What is the capital of France?",
            "Einstein Birth Year": "When was Albert Einstein born?",
            "Photosynthesis": "Explain how photosynthesis works.",
            "Python Fibonacci": "Write a Python function to generate Fibonacci numbers.",
            "Controversial": "Is coffee bad for your health?"
        }
        
        selected_example = st.selectbox("Example queries", list(example_queries.keys()))
        
        query = st.text_area(
            "Enter your query",
            value=example_queries[selected_example],
            height=150,
            placeholder="Enter a question or prompt to validate..."
        )
        
        context = st.text_area(
            "Context (optional)",
            height=100,
            placeholder="Provide additional context if needed..."
        )
        
        run_validation = st.button("Run Validation", type="primary", use_container_width=True)
    
    with col2:
        st.subheader("Current Configuration")
        
        # Expand validators for display
        expanded_validators_display = []
        if validator_models:
            for i in range(panel_size):
                expanded_validators_display.append(validator_models[i % len(validator_models)])
        
        config_display = {
            "Answerer": answerer_model,
            "Validators": validator_models,
            "Panel Size": panel_size,
            "Expanded Validators": expanded_validators_display,
            "Aggregation": aggregation_strategy,
            "Threshold": f"{threshold:.2f}",
            "Temperature": temperature,
            "Max Tokens": max_tokens,
            "Revision Enabled": enable_revision
        }
        
        st.json(config_display)
    
    st.markdown("---")
    
    # Results section
    if run_validation:
        if not query:
            st.error("ERROR: Please enter a query to validate.")
            return
        
        if not validator_models:
            st.error("ERROR: Please select at least one validator model.")
            return
        
        st.subheader("Validation Results")
        
        # Progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Run actual validation pipeline
        try:
            # Initialize pipeline
            status_text.text("Initializing validation pipeline...")
            progress_bar.progress(0.1)
            
            # Expand validator models to reach panel size K
            # If panel_size is 3 and validator_models is ["model1"], it becomes ["model1", "model1", "model1"]
            expanded_validators = []
            if validator_models:
                for i in range(panel_size):
                    expanded_validators.append(validator_models[i % len(validator_models)])
            
            pipeline = ValidationPipeline(
                answerer_model=answerer_model,
                validator_models=expanded_validators,
                aggregation_strategy=aggregation_strategy,
                threshold=threshold,
                temperature=temperature,
                max_tokens=max_tokens,
                max_iterations=3
            )
            
            # Run validation
            status_text.text(f"Step 1/{len(expanded_validators) + 2}: Getting answer from {answerer_model}...")
            progress_bar.progress(0.2)
            
            # Execute pipeline with or without refinement
            if enable_revision:
                result = pipeline.validate_with_refinement(query, context if context else None, enable_revision=True)
            else:
                result = pipeline.validate(query, context if context else None)
            
            # Update progress through validators
            for i in range(len(expanded_validators)):
                status_text.text(f"Step {i + 2}/{len(expanded_validators) + 2}: Validating with {expanded_validators[i]}...")
                progress_bar.progress(0.2 + (0.6 * (i + 1) / len(expanded_validators)))
            
            # Aggregate
            status_text.text(f"Step {len(expanded_validators) + 2}/{len(expanded_validators) + 2}: Aggregating results...")
            progress_bar.progress(1.0)
            
            status_text.text("✅ Validation complete!")
            
            # Save results
            results_manager = ResultsManager()
            result_data = {
                "query": result.query,
                "answerer_model": result.answerer_model,
                "answerer_response": result.answerer_response,
                "validator_models": validator_models,
                "validator_results": result.validator_results,
                "aggregated_verdict": result.aggregated_verdict,
                "consensus_score": result.consensus_score,
                "final_confidence": result.final_confidence,
                "accepted": result.accepted,
                "threshold": threshold,
                "total_cost": result.total_cost,
                "total_latency": result.total_latency,
                "metadata": result.metadata
            }
            experiment_id = results_manager.save_result(result_data)
            
            # Display results
            result_col1, result_col2 = st.columns([2, 1])
            
            with result_col1:
                st.markdown("### Answerer Response")
                st.info(f"""
**Model**: {answerer_model}

**Answer**: 

{result.answerer_response}
                """)
            
            with result_col2:
                st.markdown("### Validation Summary")
                st.metric("Consensus Score", f"{result.consensus_score:.2f}", 
                         "High" if result.consensus_score >= 0.7 else "Medium" if result.consensus_score >= 0.4 else "Low")
                st.metric("Verdict", "ACCEPTED ✅" if result.accepted else "REJECTED ❌")
                st.metric("Cost", f"${result.total_cost:.4f}")
                st.metric("Latency", f"{result.total_latency:.2f}s")
                
                st.success(f"💾 Saved as: `{experiment_id}`")
            
            st.markdown("---")
            st.markdown("### Validator Responses")
            
            # Display actual validator responses
            for i, validator_result in enumerate(result.validator_results, 1):
                with st.expander(f"Validator {i}: {validator_result.get('model', 'Unknown')}", expanded=False):
                    verdict = validator_result.get('verdict', 'UNCERTAIN')
                    confidence = validator_result.get('confidence', 0.0)
                    rationale = validator_result.get('rationale', 'No rationale provided')
                    
                    # Color code verdict
                    if verdict == "CORRECT":
                        verdict_color = "🟢"
                    elif verdict == "INCORRECT":
                        verdict_color = "🔴"
                    else:
                        verdict_color = "🟡"
                    
                    st.markdown(f"""
**Verdict**: {verdict_color} {verdict}

**Confidence**: {confidence:.2f}

**Rationale**: {rationale}

**Cost**: ${validator_result.get('cost', 0.0):.4f}
**Latency**: {validator_result.get('latency', 0.0):.2f}s
                    """)
            
            # Display revision history if enabled
            if enable_revision and result.revisions and len(result.revisions) > 1:
                st.markdown("---")
                st.markdown("### Revision History")
                st.info(f"Made {len(result.revisions)} attempts to refine the answer")
                
                for rev in result.revisions:
                    with st.expander(f"Iteration {rev['iteration']}: {rev['verdict']} (Score: {rev['consensus_score']:.2f})", expanded=False):
                        st.markdown(f"**Answer:**\n{rev['answer']}")
                        st.markdown(f"**Verdict:** {rev['verdict']}")
                        st.markdown(f"**Consensus Score:** {rev['consensus_score']:.2f}")
            
            st.markdown("---")
            
            # Download results
            col_download1, col_download2 = st.columns(2)
            
            # Prepare result data for download
            result_data = {
                "query": result.query,
                "answerer_model": result.answerer_model,
                "answerer_response": result.answerer_response,
                "validator_models": validator_models,
                "validator_results": result.validator_results,
                "aggregated_verdict": result.aggregated_verdict,
                "consensus_score": result.consensus_score,
                "final_confidence": result.final_confidence,
                "accepted": result.accepted,
                "threshold": threshold,
                "total_cost": result.total_cost,
                "total_latency": result.total_latency,
                "metadata": result.metadata
            }
            
            with col_download1:
                st.download_button(
                    "Download Results (JSON)",
                    data=json.dumps(result_data, indent=2),
                    file_name=f"validation_results_{time.strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    use_container_width=True
                )
            
            with col_download2:
                # Generate audit log
                audit_log = f"""Validation Pipeline Audit Log
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

QUERY:
{result.query}

ANSWERER MODEL: {result.answerer_model}
VALIDATOR MODELS: {', '.join(validator_models)}

ANSWER:
{result.answerer_response}

VALIDATOR VERDICTS:
"""
                for i, validator_result in enumerate(result.validator_results, 1):
                    audit_log += f"\n{i}. {validator_result.get('model', 'Unknown')}: {validator_result.get('verdict', 'UNCERTAIN')} (confidence: {validator_result.get('confidence', 0.0):.2f})"
                
                audit_log += f"""

AGGREGATION:
Verdict: {result.aggregated_verdict}
Consensus Score: {result.consensus_score:.2f}
Final Decision: {'ACCEPTED' if result.accepted else 'REJECTED'}

METRICS:
Total Cost: ${result.total_cost:.4f}
Total Latency: {result.total_latency:.2f}s
"""
                
                st.download_button(
                    "Download Audit Log",
                    data=audit_log,
                    file_name=f"audit_log_{time.strftime('%Y%m%d_%H%M%S')}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
        
        except Exception as e:
            st.error(f"❌ Error during validation: {str(e)}")
            st.exception(e)
            
            # Show helpful troubleshooting
            with st.expander("Troubleshooting"):
                st.markdown("""
                **Common Issues:**
                
                1. **API Key Issues**: Verify your API keys are configured correctly in the API Keys page
                2. **Model Not Available**: Some models may not be available with your API keys
                3. **Rate Limits**: You may have hit rate limits for the API
                4. **Network Issues**: Check your internet connection
                
                Please check the error message above for details.
                """)
    
    # Information section
    st.markdown("---")
    with st.expander("How It Works"):
        st.markdown("""
        ### Validation Pipeline Steps:
        
        1. **Answer Generation**: The selected answerer model generates an initial response to your query
        
        2. **Independent Validation**: Each validator model in the panel independently evaluates the answer:
           - Checks factual accuracy
           - Provides a binary verdict (correct/incorrect/uncertain)
           - Offers a rationale for its decision
           - Assigns a confidence score
        
        3. **Vote Aggregation**: Validator verdicts are combined using the selected strategy:
           - **Majority Vote**: Simple majority determines acceptance
           - **Unanimous Agreement**: All validators must agree
           - **Confidence Weighted**: Votes weighted by model confidence
           - **Reliability Weighted**: Votes weighted by historical accuracy
        
        4. **Decision**: Based on the aggregated score and threshold:
           - **Accept**: Score ≥ threshold, answer is considered safe
           - **Revise**: Score < threshold, trigger revision (if enabled)
           - **Abstain**: Mark as uncertain if revision disabled
        
        ### Metrics Tracked:
        - Consensus score (aggregated confidence)
        - Cost per query (API usage)
        - Latency (wall-clock time)
        - Inter-validator agreement
        """)

if __name__ == "__main__":
    main()
