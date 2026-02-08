# Results and Analysis Page Integration Summary

## Overview

The Results and Analysis page has been fully integrated with a persistent results storage system. Experiments are now automatically saved and can be viewed, analyzed, and compared through an interactive dashboard.

## Changes Made

### 1. Created Results Manager (`src/utils/results_manager.py`)

A comprehensive utility class for managing validation results with the following features:

**Core Functionality:**
- `save_result()` - Save validation results to disk
- `load_result()` - Load specific experiment by ID
- `list_experiments()` - List all experiments
- `get_experiments_dataframe()` - Get experiments as pandas DataFrame
- `get_statistics()` - Calculate aggregate statistics
- `get_model_statistics()` - Statistics per model
- `get_panel_size_statistics()` - Statistics by panel size
- `clear_all_results()` - Clear all stored results
- `export_to_csv()` - Export experiments to CSV
- `generate_report()` - Generate markdown report

**Storage Structure:**
```
results/
├── experiments.json          # Index of all experiments
├── exp_20241014_120000.json  # Individual experiment files
├── exp_20241014_120100.json
└── ...
```

**Data Stored:**
- Experiment ID and timestamp
- Query and context
- Answerer model and response
- Validator models and results
- Aggregated verdict and consensus score
- Cost and latency metrics
- Complete metadata

### 2. Updated Validation Pipeline (`pages/2_Validation_Pipeline.py`)

**Changes:**
- Added import for `ResultsManager`
- Automatically saves results after successful validation
- Displays experiment ID to user after saving
- Results saved with complete validation data

**Lines Modified:** 1-14, 250-292

**New Features:**
- Success message showing experiment ID: `💾 Saved as: exp_20241014_120000`
- All experiments automatically persisted to disk
- Results immediately available in Results & Analysis page

### 3. Completely Rewrote Results & Analysis Page (`pages/3_Results_and_Analysis.py`)

#### Overview Tab
**Features:**
- Real-time statistics from saved experiments:
  - Total experiments run
  - Average consensus score
  - Acceptance rate
  - Total cost across all experiments
  - Average latency
- Performance trends charts:
  - Consensus score over time (line chart)
  - Cost by answerer model (bar chart)
- Recent experiments table showing last 10 runs
- Refresh button to reload data
- Empty state message when no experiments exist

#### Experiment Details Tab
**Features:**
- Dropdown selector to choose any experiment
- Complete experiment information:
  - Experiment ID, name, timestamp
  - Verdict and acceptance status
  - Consensus score
- Full query and answer display
- Configuration details:
  - Answerer and validator models
  - Panel size and threshold
  - Consensus and confidence scores
- Individual validator responses:
  - Color-coded verdicts (🟢 CORRECT, 🔴 INCORRECT, 🟡 UNCERTAIN)
  - Confidence scores
  - Cost and latency per validator
  - Complete rationales
- Performance metrics summary

#### Comparative Analysis Tab
**Features:**
- **Panel Size Comparison:**
  - Interactive metric selector (consensus, acceptance rate, cost, latency)
  - Line chart showing metric vs panel size
  - Detailed statistics table
  
- **Model Performance Comparison:**
  - Bar chart of average consensus by model
  - Detailed statistics table with:
    - Experiment count per model
    - Average consensus score
    - Acceptance rate
    - Average cost and latency
  
- **Verdict Distribution:**
  - Pie chart showing distribution of CORRECT/INCORRECT/UNCERTAIN verdicts
  
- **Cost vs Consensus Analysis:**
  - Scatter plot with:
    - X-axis: Total cost
    - Y-axis: Consensus score
    - Color: Answerer model
    - Size: Panel size
    - Hover: Query and acceptance status

#### Export Section
**Features:**
- **CSV Export**: All experiments in tabular format
- **JSON Export**: Complete experiment data with all metadata
- **Markdown Report**: Formatted report with:
  - Summary statistics
  - Model performance table
  - Panel size analysis
  - Recent experiments with details

All exports include timestamp in filename for organization.

### 4. Updated Main Summary Page (`0_Summary.py`)

**Changes:**
- Added import for `ResultsManager`
- Updated metrics to show real data:
  - Experiments Run (from saved results)
  - Average Consensus Score (calculated from all experiments)
  - Acceptance Rate (percentage of accepted validations)
  - Total Cost (sum of all experiment costs)

**Lines Modified:** 1-10, 75-91

## Usage Examples

### Running and Saving Experiments

```python
# In Validation Pipeline page
1. Configure pipeline settings
2. Enter query
3. Click "Run Validation"
4. Results automatically saved
5. Experiment ID displayed
```

### Viewing Results

```python
# Navigate to Results & Analysis page
1. Overview tab - See aggregate statistics and trends
2. Experiment Details - Select and view specific experiment
3. Comparative Analysis - Compare across models and panel sizes
4. Export - Download results in CSV/JSON/Markdown format
```

### Accessing Results Programmatically

```python
from src.utils.results_manager import ResultsManager

# Initialize manager
rm = ResultsManager()

# Get statistics
stats = rm.get_statistics()
print(f"Total experiments: {stats['total_experiments']}")
print(f"Average consensus: {stats['avg_consensus_score']:.2f}")

# List all experiments
experiments = rm.list_experiments()
for exp in experiments:
    print(f"{exp['experiment_id']}: {exp['query']}")

# Load specific experiment
experiment = rm.load_result('exp_20241014_120000')
print(f"Query: {experiment['query']}")
print(f"Answer: {experiment['answerer_response']}")

# Get model statistics
model_stats = rm.get_model_statistics()
print(model_stats)

# Export to CSV
csv_path = rm.export_to_csv()
print(f"Exported to: {csv_path}")

# Generate report
report = rm.generate_report()
print(report)
```

## Data Flow

```
User Query (Validation Pipeline)
    ↓
ValidationPipeline.validate()
    ↓
ValidationResult
    ↓
ResultsManager.save_result()
    ↓
Disk Storage (results/)
    ↓
ResultsManager.load_result()
    ↓
Results & Analysis Page
```

## Statistics Calculated

### Overall Statistics
- Total experiments run
- Average consensus score across all experiments
- Acceptance rate (% of experiments accepted)
- Total cost (sum of all costs)
- Average cost per experiment
- Average latency per experiment
- Correct rate (% with CORRECT verdict)

### Model Statistics (per answerer model)
- Number of experiments
- Average consensus score
- Acceptance rate
- Average cost
- Average latency

### Panel Size Statistics (per panel size)
- Number of experiments
- Average consensus score
- Acceptance rate
- Average cost
- Average latency

## Visualizations

### Overview Tab
1. **Consensus Score Over Time**: Line chart tracking consensus across experiments
2. **Cost by Model**: Bar chart showing total cost per answerer model

### Comparative Analysis Tab
1. **Panel Size vs Metric**: Line chart showing how metrics change with panel size
2. **Model Performance**: Bar chart comparing average consensus by model
3. **Verdict Distribution**: Pie chart of verdict types
4. **Cost vs Consensus**: Scatter plot showing relationship between cost and consensus

## Export Formats

### CSV Export
- All experiments in tabular format
- Columns: experiment_id, experiment_name, timestamp, query, answerer_model, validator_models, verdict, consensus_score, accepted, cost, latency, etc.
- Suitable for Excel, pandas analysis, or database import

### JSON Export
- Complete experiment data
- Includes all metadata, validator results, and configuration
- Suitable for programmatic processing or backup

### Markdown Report
- Human-readable formatted report
- Sections:
  - Summary statistics
  - Model performance table
  - Panel size analysis table
  - Recent experiments with details
- Suitable for documentation or sharing

## File Structure

```
results/
├── experiments.json                 # Master index
├── exp_20241014_120000.json        # Individual experiments
├── exp_20241014_120100.json
├── exp_20241014_120200.json
└── experiments_20241014_120000.csv # Exported data (optional)
```

## Key Features

✅ **Automatic Saving**: Every validation run is automatically saved
✅ **Persistent Storage**: Results survive between sessions
✅ **Rich Analytics**: Multiple views and visualizations
✅ **Comparative Analysis**: Compare models, panel sizes, and configurations
✅ **Export Capabilities**: CSV, JSON, and Markdown formats
✅ **Real-time Updates**: Refresh button to reload latest data
✅ **Detailed Drill-down**: View complete details of any experiment
✅ **Performance Tracking**: Monitor consensus, cost, and latency trends

## Empty States

The page gracefully handles cases with no data:
- Overview: "No experiments run yet..." message
- Experiment Details: "No experiments have been run yet..." message
- Comparative Analysis: "No experiments to compare yet..." message
- Export: "No experiments to export..." message

## Error Handling

- Validates experiment IDs before loading
- Handles missing or corrupted data gracefully
- Returns empty DataFrames when no data available
- Division by zero protection in statistics calculations

## Testing

### Manual Testing
1. Run validation in Validation Pipeline
2. Navigate to Results & Analysis
3. Verify experiment appears in Overview
4. Select experiment in Experiment Details
5. View charts in Comparative Analysis
6. Export data and verify contents

### Automated Testing
```python
# Test saving and loading
from src.utils.results_manager import ResultsManager

rm = ResultsManager()

# Save test result
test_data = {
    "query": "Test query",
    "answerer_model": "gpt-5-nano",
    "answerer_response": "Test answer",
    "validator_models": ["claude-3-5-sonnet-20241022"],
    "validator_results": [{"verdict": "CORRECT", "confidence": 0.9}],
    "aggregated_verdict": "CORRECT",
    "consensus_score": 0.9,
    "final_confidence": 0.9,
    "accepted": True,
    "threshold": 0.6,
    "total_cost": 0.001,
    "total_latency": 1.5,
    "metadata": {}
}

exp_id = rm.save_result(test_data)
print(f"Saved: {exp_id}")

# Load and verify
loaded = rm.load_result(exp_id)
assert loaded['query'] == "Test query"
print("✅ Save/load test passed")

# Test statistics
stats = rm.get_statistics()
assert stats['total_experiments'] > 0
print("✅ Statistics test passed")
```

## Performance Considerations

- **File I/O**: Each experiment is a separate JSON file for fast individual access
- **Index File**: experiments.json provides quick listing without loading all files
- **Lazy Loading**: Full experiment data only loaded when needed
- **DataFrame Caching**: Consider caching DataFrames in session state for large datasets

## Future Enhancements

Potential improvements:
1. **Database Backend**: Replace JSON files with SQLite or PostgreSQL
2. **Search/Filter**: Add search and filtering in experiment list
3. **Batch Operations**: Delete multiple experiments, bulk export
4. **Data Visualization**: More chart types and interactive filters
5. **Dataset Integration**: Connect with TruthfulQA, FEVER, etc.
6. **Comparison Mode**: Side-by-side comparison of 2+ experiments
7. **Notes/Tags**: Add user notes and tags to experiments
8. **Cost Optimization**: Suggestions based on cost/performance analysis

## Verification Checklist

- [x] Results automatically saved after validation
- [x] Overview tab shows real statistics
- [x] Experiment Details tab loads and displays full data
- [x] Comparative Analysis shows charts and tables
- [x] Export buttons generate correct files
- [x] Empty states handled gracefully
- [x] No linting errors
- [x] Main summary page updated with real stats
- [x] All visualizations working correctly
- [x] Data persists between sessions

## Conclusion

The Results and Analysis page is now fully functional with:
- ✅ Automatic result persistence
- ✅ Rich interactive dashboard
- ✅ Multiple visualization types
- ✅ Comparative analysis capabilities
- ✅ Export in multiple formats
- ✅ Real-time statistics

Users can now run experiments, view detailed results, compare configurations, and export data for further analysis!

