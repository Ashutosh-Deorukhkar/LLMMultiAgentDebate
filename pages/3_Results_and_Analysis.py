"""
Results and Analysis Page
View experiment results, metrics, and comparative analysis
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
import json
sys.path.append(str(Path(__file__).parent.parent))

from src.utils.results_manager import ResultsManager

# Page configuration
st.set_page_config(
    page_title="Results & Analysis",
    page_icon="📋",
    layout="wide"
)

def main():
    st.title("Results & Analysis")
    st.markdown("View experiment results, metrics, and comparative analysis")
    
    # Initialize results manager
    results_manager = ResultsManager()
    
    # Add refresh button
    col_refresh, col_clear = st.columns([1, 5])
    with col_refresh:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()
    
    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["Overview", "Experiment Details", "Comparative Analysis"])
    
    with tab1:
        st.subheader("Experiment Overview")
        
        # Get statistics
        stats = results_manager.get_statistics()
        experiments = results_manager.list_experiments()
        
        # Summary metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Experiments", stats['total_experiments'])
        
        with col2:
            st.metric("Avg. Consensus", f"{stats['avg_consensus_score']:.2f}")
        
        with col3:
            st.metric("Acceptance Rate", f"{stats['acceptance_rate']:.1%}")
        
        with col4:
            st.metric("Total Cost", f"${stats['total_cost']:.4f}")
        
        with col5:
            st.metric("Avg. Latency", f"{stats['avg_latency']:.2f}s")
        
        if stats['total_experiments'] == 0:
            st.markdown("---")
            st.info("No experiments run yet. Go to the Validation Pipeline to run your first experiment.")
            return
        
        st.markdown("---")
        
        # Performance Trends
        st.subheader("Performance Trends")
        
        df = results_manager.get_experiments_dataframe()
        
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            # Consensus score over time
            st.markdown("**Consensus Score Over Time**")
            fig = px.line(
                df, 
                x=df.index, 
                y='consensus_score',
                markers=True,
                labels={'x': 'Experiment', 'consensus_score': 'Consensus Score'}
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        with chart_col2:
            # Cost by model
            st.markdown("**Cost by Answerer Model**")
            model_costs = df.groupby('answerer_model')['total_cost'].sum().reset_index()
            fig = px.bar(
                model_costs, 
                x='answerer_model', 
                y='total_cost',
                labels={'answerer_model': 'Model', 'total_cost': 'Total Cost ($)'}
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        
        # Recent experiments
        st.subheader("Recent Experiments")
        
        # Show last 10 experiments
        recent_df = df.tail(10)[['experiment_name', 'query', 'answerer_model', 
                                  'aggregated_verdict', 'consensus_score', 'accepted', 
                                  'total_cost', 'total_latency']].copy()
        recent_df['consensus_score'] = recent_df['consensus_score'].apply(lambda x: f"{x:.2f}")
        recent_df['total_cost'] = recent_df['total_cost'].apply(lambda x: f"${x:.4f}")
        recent_df['total_latency'] = recent_df['total_latency'].apply(lambda x: f"{x:.2f}s")
        
        st.dataframe(recent_df, use_container_width=True, hide_index=True)
    
    with tab2:
        st.subheader("Experiment Details")
        
        experiments = results_manager.list_experiments()
        
        if not experiments:
            st.info("No experiments have been run yet. Go to the Validation Pipeline to run your first experiment.")
        else:
            # Experiment selector
            experiment_options = {
                f"{exp['experiment_name']} ({exp['experiment_id']})": exp['experiment_id'] 
                for exp in reversed(experiments)
            }
            
            selected_name = st.selectbox("Select Experiment", list(experiment_options.keys()))
            selected_id = experiment_options[selected_name]
            
            # Load full experiment data
            experiment_data = results_manager.load_result(selected_id)
            
            if experiment_data:
                # Experiment info
                st.markdown("### Experiment Information")
                info_col1, info_col2, info_col3 = st.columns(3)
                
                with info_col1:
                    st.markdown(f"**ID**: `{experiment_data['experiment_id']}`")
                    st.markdown(f"**Name**: {experiment_data['experiment_name']}")
                
                with info_col2:
                    st.markdown(f"**Timestamp**: {experiment_data['timestamp']}")
                    st.markdown(f"**Verdict**: {experiment_data['aggregated_verdict']}")
                
                with info_col3:
                    st.markdown(f"**Accepted**: {'✅ Yes' if experiment_data['accepted'] else '❌ No'}")
                    st.markdown(f"**Consensus**: {experiment_data['consensus_score']:.2f}")
                
                st.markdown("---")
                
                # Query and Answer
                st.markdown("### Query & Answer")
                
                st.markdown("**Query:**")
                st.info(experiment_data['query'])
                
                st.markdown("**Answer:**")
                st.success(f"**Model**: {experiment_data['answerer_model']}\n\n{experiment_data['answerer_response']}")
                
                st.markdown("---")
                
                # Configuration
                st.markdown("### Configuration")
                config_col1, config_col2 = st.columns(2)
                
                with config_col1:
                    st.json({
                        "Answerer": experiment_data['answerer_model'],
                        "Validators": experiment_data['validator_models'],
                        "Panel Size": len(experiment_data['validator_results'])
                    })
                
                with config_col2:
                    metadata = experiment_data.get('metadata', {})
                    st.json({
                        "Threshold": experiment_data.get('threshold', 'N/A'),
                        "Consensus Score": f"{experiment_data['consensus_score']:.2f}",
                        "Final Confidence": f"{experiment_data['final_confidence']:.2f}",
                        "Num Validators": metadata.get('num_validators', 'N/A')
                    })
                
                st.markdown("---")
                
                # Validator Results
                st.markdown("### Validator Responses")
                
                for i, validator_result in enumerate(experiment_data['validator_results'], 1):
                    verdict = validator_result.get('verdict', 'UNCERTAIN')
                    
                    # Color code verdict
                    if verdict == "CORRECT":
                        verdict_color = "🟢"
                    elif verdict == "INCORRECT":
                        verdict_color = "🔴"
                    else:
                        verdict_color = "🟡"
                    
                    with st.expander(f"{verdict_color} Validator {i}: {validator_result.get('model', 'Unknown')} - {verdict}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Verdict**: {verdict}")
                            st.markdown(f"**Confidence**: {validator_result.get('confidence', 0.0):.2f}")
                        
                        with col2:
                            st.markdown(f"**Cost**: ${validator_result.get('cost', 0.0):.4f}")
                            st.markdown(f"**Latency**: {validator_result.get('latency', 0.0):.2f}s")
                        
                        st.markdown(f"**Rationale**:")
                        st.write(validator_result.get('rationale', 'No rationale provided'))
                
                st.markdown("---")
                
                # Performance Metrics
                st.markdown("### Performance Metrics")
                metric_col1, metric_col2, metric_col3 = st.columns(3)
                
                with metric_col1:
                    st.metric("Total Cost", f"${experiment_data['total_cost']:.4f}")
                
                with metric_col2:
                    st.metric("Total Latency", f"{experiment_data['total_latency']:.2f}s")
                
                with metric_col3:
                    avg_validator_confidence = sum(v.get('confidence', 0) for v in experiment_data['validator_results']) / len(experiment_data['validator_results'])
                    st.metric("Avg Validator Confidence", f"{avg_validator_confidence:.2f}")
    
    with tab3:
        st.subheader("Comparative Analysis")
        
        experiments = results_manager.list_experiments()
        
        if not experiments:
            st.info("No experiments to compare yet. Run multiple experiments to see comparative analysis.")
        else:
            # Panel Size Comparison
            st.markdown("### Panel Size Comparison")
            
            panel_stats = results_manager.get_panel_size_statistics()
            
            if not panel_stats.empty:
                metric_choice = st.selectbox(
                    "Select Metric",
                    ["avg_consensus", "acceptance_rate", "avg_cost", "avg_latency"]
                )
                
                metric_labels = {
                    "avg_consensus": "Average Consensus Score",
                    "acceptance_rate": "Acceptance Rate",
                    "avg_cost": "Average Cost ($)",
                    "avg_latency": "Average Latency (s)"
                }
                
                fig = px.line(
                    panel_stats, 
                    x='panel_size', 
                    y=metric_choice, 
                    markers=True,
                    title=f"{metric_labels[metric_choice]} vs Panel Size",
                    labels={'panel_size': 'Panel Size', metric_choice: metric_labels[metric_choice]}
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.dataframe(panel_stats, use_container_width=True, hide_index=True)
            else:
                st.info("Run experiments with different panel sizes to see comparison.")
            
            st.markdown("---")
            
            # Model Performance Comparison
            st.markdown("### Model Performance Comparison")
            
            model_stats = results_manager.get_model_statistics()
            
            if not model_stats.empty:
                fig = go.Figure()
                
                fig.add_trace(go.Bar(
                    x=model_stats['model'],
                    y=model_stats['avg_consensus'],
                    name='Avg Consensus',
                    marker_color='lightblue'
                ))
                
                fig.update_layout(
                    height=400, 
                    title="Model Performance: Average Consensus Score",
                    xaxis_title="Model",
                    yaxis_title="Average Consensus Score"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.markdown("#### Detailed Model Statistics")
                display_stats = model_stats.copy()
                display_stats['avg_consensus'] = display_stats['avg_consensus'].apply(lambda x: f"{x:.2f}")
                display_stats['acceptance_rate'] = display_stats['acceptance_rate'].apply(lambda x: f"{x:.1%}")
                display_stats['avg_cost'] = display_stats['avg_cost'].apply(lambda x: f"${x:.4f}")
                display_stats['avg_latency'] = display_stats['avg_latency'].apply(lambda x: f"{x:.2f}s")
                
                st.dataframe(display_stats, use_container_width=True, hide_index=True)
            else:
                st.info("Run experiments with different models to see comparison.")
            
            st.markdown("---")
            
            # Verdict Distribution
            st.markdown("### Verdict Distribution")
            
            df = results_manager.get_experiments_dataframe()
            verdict_counts = df['aggregated_verdict'].value_counts().reset_index()
            verdict_counts.columns = ['Verdict', 'Count']
            
            fig = px.pie(
                verdict_counts, 
                values='Count', 
                names='Verdict',
                title='Distribution of Validation Verdicts'
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("---")
            
            # Cost vs Consensus Scatter
            st.markdown("### Cost vs Consensus Analysis")
            
            fig = px.scatter(
                df,
                x='total_cost',
                y='consensus_score',
                color='answerer_model',
                size='num_validators',
                hover_data=['query', 'accepted'],
                title='Cost vs Consensus Score',
                labels={
                    'total_cost': 'Total Cost ($)',
                    'consensus_score': 'Consensus Score',
                    'answerer_model': 'Answerer Model',
                    'num_validators': 'Panel Size'
                }
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Export section
    st.markdown("---")
    st.subheader("Export Results")
    
    experiments = results_manager.list_experiments()
    
    if experiments:
        export_col1, export_col2, export_col3 = st.columns(3)
        
        with export_col1:
            # Generate CSV
            df = results_manager.get_experiments_dataframe()
            csv_data = df.to_csv(index=False)
            
            st.download_button(
                "📊 Download CSV",
                data=csv_data,
                file_name=f"experiments_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with export_col2:
            # Generate JSON
            json_data = json.dumps(experiments, indent=2)
            
            st.download_button(
                "📋 Download JSON",
                data=json_data,
                file_name=f"experiments_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )
        
        with export_col3:
            # Generate Report
            report_data = results_manager.generate_report()
            
            st.download_button(
                "📄 Download Report",
                data=report_data,
                file_name=f"report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True
            )
    else:
        st.info("No experiments to export. Run experiments first.")

if __name__ == "__main__":
    main()
