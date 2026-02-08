"""
Main Streamlit Application for Panel-of-LLMs Validation Pipeline
"""

import streamlit as st
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from src.utils.results_manager import ResultsManager

# Page configuration
st.set_page_config(
    page_title="Panel-of-LLMs Validation",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Main page content
def main():
    st.title("Panel-of-LLMs Validation Pipeline")
    st.markdown("### Reducing Hallucinations via Multi-Model Consensus")
    
    st.markdown("""
    ---
    ## Welcome to the Panel-of-LLMs Research Platform
    
    This application implements a panel-based validation system to reduce hallucinations 
    in LLM outputs through cross-model agreement.
    
    ### Getting Started
    
    1. **Configure API Keys**: Navigate to the **API Keys** page in the sidebar
    2. **Run Validation**: Use the **Validation Pipeline** to test queries
    3. **View Results**: Check the **Results & Analysis** page for metrics
    
    ### Project Overview
    
    **Core Hypothesis**: Inter-model agreement among heterogeneous validators is a strong 
    signal that an answer is factually correct; conversely, disagreement flags potential 
    hallucinations.
    
    **Pipeline Steps**:
    1. **Answerer (A)**: A selected LLM produces an initial answer
    2. **Validators (V₁...Vₖ)**: K diverse LLMs independently validate the answer
    3. **Aggregator**: Combine validator votes (majority, weighted, etc.)
    4. **Decision**: Accept, revise, or abstain based on aggregated verdict
    
    ### Research Goals
    
    - Design and implement a panel-of-LLMs validation pipeline
    - Reduce hallucination rate at inference time without fine-tuning
    - Evaluate trade-offs between accuracy, cost, and latency
    - Study how panel size and model diversity affect factuality
    
    ### Datasets
    
    - **TruthfulQA**: General knowledge misbeliefs
    - **FEVER**: Claim verification
    - **HotpotQA**: Multi-hop reasoning
    - **GSM8K**: Math consistency
    
    ---
    
    ### Authors
    
    **Austin Perez** - a.m.perez@wustl.edu  
    **Ashutosh Deorukhkar** - a.deorukhkar@wustl.edu
    
    **Course**: CSE 5610: Large Language Models  
    **Instructor**: Professor Jiaxin Huang
    """)
    
    # Quick stats from actual experiments
    results_manager = ResultsManager()
    stats = results_manager.get_statistics()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Experiments Run", stats['total_experiments'])
    
    with col2:
        st.metric("Avg. Consensus Score", f"{stats['avg_consensus_score']:.2f}" if stats['total_experiments'] > 0 else "N/A")
    
    with col3:
        st.metric("Acceptance Rate", f"{stats['acceptance_rate']:.1%}" if stats['total_experiments'] > 0 else "N/A")
    
    with col4:
        st.metric("Total Cost", f"${stats['total_cost']:.4f}")

if __name__ == "__main__":
    main()
