"""
Results Manager
Utilities for storing, loading, and managing validation results
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd


class ResultsManager:
    """Manager for storing and retrieving validation results"""
    
    RESULTS_DIR = Path("results")
    EXPERIMENTS_FILE = RESULTS_DIR / "experiments.json"
    
    def __init__(self):
        """Initialize results manager"""
        self.RESULTS_DIR.mkdir(exist_ok=True)
    
    def save_result(
        self,
        result_data: Dict[str, Any],
        experiment_name: Optional[str] = None
    ) -> str:
        """
        Save a validation result
        
        Args:
            result_data: ValidationResult data (from pipeline.to_dict())
            experiment_name: Optional name for the experiment
            
        Returns:
            Experiment ID
        """
        # Generate experiment ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        experiment_id = f"exp_{timestamp}"
        
        # Add metadata
        result_data['experiment_id'] = experiment_id
        result_data['timestamp'] = datetime.now().isoformat()
        result_data['experiment_name'] = experiment_name or experiment_id
        
        # Save individual result file
        result_file = self.RESULTS_DIR / f"{experiment_id}.json"
        with open(result_file, 'w') as f:
            json.dump(result_data, f, indent=2)
        
        # Update experiments index
        self._update_experiments_index(result_data)
        
        return experiment_id
    
    def _update_experiments_index(self, result_data: Dict[str, Any]):
        """Update the experiments index file"""
        # Load existing index
        experiments = []
        if self.EXPERIMENTS_FILE.exists():
            with open(self.EXPERIMENTS_FILE, 'r') as f:
                experiments = json.load(f)
        
        # Add new experiment summary
        summary = {
            'experiment_id': result_data['experiment_id'],
            'experiment_name': result_data['experiment_name'],
            'timestamp': result_data['timestamp'],
            'query': result_data['query'],
            'answerer_model': result_data['answerer_model'],
            'validator_models': result_data['validator_models'],
            'aggregated_verdict': result_data['aggregated_verdict'],
            'consensus_score': result_data['consensus_score'],
            'accepted': result_data['accepted'],
            'total_cost': result_data['total_cost'],
            'total_latency': result_data['total_latency'],
            'num_validators': len(result_data['validator_results'])
        }
        
        experiments.append(summary)
        
        # Save updated index
        with open(self.EXPERIMENTS_FILE, 'w') as f:
            json.dump(experiments, f, indent=2)
    
    def load_result(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """
        Load a specific validation result
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            Result data or None if not found
        """
        result_file = self.RESULTS_DIR / f"{experiment_id}.json"
        
        if not result_file.exists():
            return None
        
        with open(result_file, 'r') as f:
            return json.load(f)
    
    def list_experiments(self) -> List[Dict[str, Any]]:
        """
        List all experiments
        
        Returns:
            List of experiment summaries
        """
        if not self.EXPERIMENTS_FILE.exists():
            return []
        
        with open(self.EXPERIMENTS_FILE, 'r') as f:
            return json.load(f)
    
    def get_experiments_dataframe(self) -> pd.DataFrame:
        """
        Get experiments as a pandas DataFrame
        
        Returns:
            DataFrame with experiment data
        """
        experiments = self.list_experiments()
        
        if not experiments:
            return pd.DataFrame()
        
        return pd.DataFrame(experiments)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Calculate aggregate statistics across all experiments
        
        Returns:
            Dictionary of statistics
        """
        experiments = self.list_experiments()
        
        if not experiments:
            return {
                'total_experiments': 0,
                'avg_consensus_score': 0.0,
                'acceptance_rate': 0.0,
                'total_cost': 0.0,
                'avg_cost': 0.0,
                'avg_latency': 0.0,
                'total_queries': 0
            }
        
        df = pd.DataFrame(experiments)
        
        return {
            'total_experiments': len(experiments),
            'avg_consensus_score': df['consensus_score'].mean(),
            'acceptance_rate': df['accepted'].mean(),
            'total_cost': df['total_cost'].sum(),
            'avg_cost': df['total_cost'].mean(),
            'avg_latency': df['total_latency'].mean(),
            'total_queries': len(experiments),
            'correct_rate': (df['aggregated_verdict'] == 'CORRECT').mean() if 'aggregated_verdict' in df.columns else 0.0
        }
    
    def get_model_statistics(self) -> pd.DataFrame:
        """
        Calculate statistics per model
        
        Returns:
            DataFrame with model statistics
        """
        experiments = self.list_experiments()
        
        if not experiments:
            return pd.DataFrame()
        
        # Aggregate by answerer model
        model_stats = {}
        
        for exp in experiments:
            model = exp['answerer_model']
            
            if model not in model_stats:
                model_stats[model] = {
                    'model': model,
                    'count': 0,
                    'avg_consensus': 0.0,
                    'acceptance_rate': 0.0,
                    'avg_cost': 0.0,
                    'avg_latency': 0.0
                }
            
            stats = model_stats[model]
            stats['count'] += 1
            stats['avg_consensus'] += exp['consensus_score']
            stats['acceptance_rate'] += 1 if exp['accepted'] else 0
            stats['avg_cost'] += exp['total_cost']
            stats['avg_latency'] += exp['total_latency']
        
        # Calculate averages
        for model, stats in model_stats.items():
            count = stats['count']
            stats['avg_consensus'] /= count
            stats['acceptance_rate'] /= count
            stats['avg_cost'] /= count
            stats['avg_latency'] /= count
        
        return pd.DataFrame(list(model_stats.values()))
    
    def get_panel_size_statistics(self) -> pd.DataFrame:
        """
        Calculate statistics by panel size
        
        Returns:
            DataFrame with panel size statistics
        """
        experiments = self.list_experiments()
        
        if not experiments:
            return pd.DataFrame()
        
        # Aggregate by panel size
        panel_stats = {}
        
        for exp in experiments:
            size = exp['num_validators']
            
            if size not in panel_stats:
                panel_stats[size] = {
                    'panel_size': size,
                    'count': 0,
                    'avg_consensus': 0.0,
                    'acceptance_rate': 0.0,
                    'avg_cost': 0.0,
                    'avg_latency': 0.0
                }
            
            stats = panel_stats[size]
            stats['count'] += 1
            stats['avg_consensus'] += exp['consensus_score']
            stats['acceptance_rate'] += 1 if exp['accepted'] else 0
            stats['avg_cost'] += exp['total_cost']
            stats['avg_latency'] += exp['total_latency']
        
        # Calculate averages
        for size, stats in panel_stats.items():
            count = stats['count']
            stats['avg_consensus'] /= count
            stats['acceptance_rate'] /= count
            stats['avg_cost'] /= count
            stats['avg_latency'] /= count
        
        df = pd.DataFrame(list(panel_stats.values()))
        return df.sort_values('panel_size')
    
    def clear_all_results(self):
        """Clear all stored results (use with caution!)"""
        if self.EXPERIMENTS_FILE.exists():
            self.EXPERIMENTS_FILE.unlink()
        
        # Remove all experiment files
        for file in self.RESULTS_DIR.glob("exp_*.json"):
            file.unlink()
    
    def export_to_csv(self, output_path: Optional[Path] = None) -> Path:
        """
        Export all experiments to CSV
        
        Args:
            output_path: Optional output path
            
        Returns:
            Path to CSV file
        """
        df = self.get_experiments_dataframe()
        
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.RESULTS_DIR / f"experiments_{timestamp}.csv"
        
        df.to_csv(output_path, index=False)
        return output_path
    
    def generate_report(self) -> str:
        """
        Generate a markdown report of all experiments
        
        Returns:
            Markdown-formatted report
        """
        stats = self.get_statistics()
        
        report = f"""# Validation Pipeline Experiment Report

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary Statistics

- **Total Experiments**: {stats['total_experiments']}
- **Average Consensus Score**: {stats['avg_consensus_score']:.2f}
- **Acceptance Rate**: {stats['acceptance_rate']:.1%}
- **Total Cost**: ${stats['total_cost']:.4f}
- **Average Cost per Query**: ${stats['avg_cost']:.4f}
- **Average Latency**: {stats['avg_latency']:.2f}s

## Model Performance

"""
        
        model_stats = self.get_model_statistics()
        if not model_stats.empty:
            report += model_stats.to_markdown(index=False)
        else:
            report += "No model statistics available.\n"
        
        report += "\n\n## Panel Size Analysis\n\n"
        
        panel_stats = self.get_panel_size_statistics()
        if not panel_stats.empty:
            report += panel_stats.to_markdown(index=False)
        else:
            report += "No panel size statistics available.\n"
        
        report += "\n\n## Recent Experiments\n\n"
        
        experiments = self.list_experiments()
        if experiments:
            # Show last 10 experiments
            recent = experiments[-10:]
            for exp in reversed(recent):
                report += f"""
### {exp['experiment_name']}
- **ID**: {exp['experiment_id']}
- **Time**: {exp['timestamp']}
- **Query**: {exp['query']}
- **Answerer**: {exp['answerer_model']}
- **Verdict**: {exp['aggregated_verdict']}
- **Consensus**: {exp['consensus_score']:.2f}
- **Accepted**: {exp['accepted']}
- **Cost**: ${exp['total_cost']:.4f}

"""
        else:
            report += "No experiments recorded.\n"
        
        return report

