import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import re
import random
from sklearn.feature_extraction.text import CountVectorizer
import os

# Configuration
CSV_PATH = "commit_analysis.csv"  # Path to your commit analysis CSV
OUTPUT_DIR = "evaluation_results"  # Directory to save results
SAMPLE_SIZE = 50  # Number of commits to sample for detailed analysis

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_and_prepare_data():
    """Load the commit data from CSV and perform initial preparation."""
    print(f"Loading data from {CSV_PATH}...")
    
    try:
        df = pd.read_csv(CSV_PATH)
        print(f"Loaded {len(df)} commits")
        return df
    except FileNotFoundError:
        print(f"Error: Could not find {CSV_PATH}")
        print("Please make sure the commit_analysis.csv file exists in the current directory")
        exit(1)
    except Exception as e:
        print(f"Error loading data: {e}")
        exit(1)

def sample_commits(df, n=SAMPLE_SIZE):
    """Select a stratified random sample of commits for detailed analysis."""
    # Group commits by type (using LLM inference as proxy)
    if 'LLM Inference (fix type)' in df.columns:
        groups = df.groupby('LLM Inference (fix type)')
        
        # Calculate proportional sample sizes for each group
        total = len(df)
        samples = []
        
        for name, group in groups:
            # Calculate proportional sample size (minimum 1)
            group_size = max(1, int(n * len(group) / total))
            # Sample from group
            if len(group) > group_size:
                group_sample = group.sample(group_size)
            else:
                group_sample = group
            samples.append(group_sample)
        
        # Combine samples
        sampled_df = pd.concat(samples)
        
        # If we have too many, randomly remove some
        if len(sampled_df) > n:
            sampled_df = sampled_df.sample(n)
        # If we have too few, add more randomly
        elif len(sampled_df) < n:
            remaining = df[~df.index.isin(sampled_df.index)]
            additional = remaining.sample(n - len(sampled_df))
            sampled_df = pd.concat([sampled_df, additional])
    else:
        # Simple random sample if no categorization column
        sampled_df = df.sample(min(n, len(df)))
    
    print(f"Created stratified sample of {len(sampled_df)} commits")
    return sampled_df

def classify_commit_type(row):
    """Classify commit by type based on file paths and diff content."""
    file_path = str(row.get('Filename', ''))
    diff = str(row.get('Diff', ''))
    
    # Classify based on file extension and content
    if '.yaml' in file_path.lower() or '.yml' in file_path.lower():
        if 'regex' in diff.lower():
            return 'Regex'
        else:
            return 'Config'
    elif 'test' in file_path.lower():
        return 'Test'
    elif any(ext in file_path.lower() for ext in ['.html', '.css', '.js']):
        return 'UI'
    elif 'exception' in diff.lower() or 'error' in diff.lower() or 'try' in diff.lower():
        return 'Error handling'
    elif '.py' in file_path.lower() and ('db' in file_path.lower() or 'database' in file_path.lower()):
        return 'Database'
    else:
        return 'Other'

def count_modified_files(row):
    """Count number of modified files in a commit."""
    try:
        # If the files are stored as a list representation
        files_str = row.get('List of modified files', '[]')
        if isinstance(files_str, str):
            # Try to evaluate string representation of list
            files = eval(files_str)
            if isinstance(files, list):
                return len(files)
        
        # Fallback to counting commas if stored as comma-separated
        return files_str.count(',') + 1 if files_str else 0
    except:
        return 0

def evaluate_message_precision(row, message_type='developer'):
    """
    Evaluate the precision of a commit message.
    
    This is a simple heuristic - in a real implementation, you would 
    likely want human evaluators to rate each message.
    
    Returns:
    0 - Imprecise
    1 - Partially precise
    2 - Highly precise
    """
    if message_type == 'developer':
        message = row.get('Message', '')
    elif message_type == 'llm':
        message = row.get('LLM Inference (fix type)', '')
    elif message_type == 'rectifier':
        message = row.get('Rectified Message', '')
    else:
        return 0
    
    file_path = str(row.get('Filename', ''))
    diff = str(row.get('Diff', ''))
    
    # Extract key elements from the diff
    diff_lines = diff.lower().split('\n')
    changed_content = ' '.join([line[1:] for line in diff_lines if line.startswith('+') or line.startswith('-')])
    
    # File specificity - does message mention the file or its components?
    file_specificity = 0
    if file_path:
        file_parts = re.split(r'[/\\.]', file_path)
        file_parts = [part.lower() for part in file_parts if part and len(part) > 2]
        
        # Check if any file parts are mentioned in the message
        if any(part in message.lower() for part in file_parts):
            file_specificity = 1
    
    # Content specificity - does message describe what was changed?
    content_specificity = 0
    # Extract significant words from the diff (excluding common code syntax)
    diff_words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9_]{2,}\b', changed_content)
    if diff_words:
        # Check if any significant diff words are in the message
        if any(word in message.lower() for word in diff_words):
            content_specificity = 1
    
    # Behavioral description - does message explain why/how the change helps?
    behavioral = 0
    behavioral_terms = ['fix', 'solve', 'handle', 'improve', 'prevent', 'enable', 'allow', 'update', 'upgrade']
    if any(term in message.lower() for term in behavioral_terms):
        behavioral = 1
    
    # Calculate overall score
    score = file_specificity + content_specificity + behavioral
    
    # Map to 3-point scale
    if score >= 2:  # Good coverage of what/where/why
        return 2  # Highly precise
    elif score >= 1:  # Some relevant information
        return 1  # Partially precise
    else:  # Little useful information
        return 0  # Imprecise

def analyze_commits(df, sample_df):
    """Perform comprehensive analysis on commits."""
    print("Analyzing commits...")
    
    # Add classifications
    sample_df['Commit Type'] = sample_df.apply(classify_commit_type, axis=1)
    sample_df['File Count'] = sample_df.apply(count_modified_files, axis=1)
    sample_df['Is Multi-file'] = sample_df['File Count'] > 1
    
    # Evaluate message precision
    sample_df['Developer Precision'] = sample_df.apply(lambda row: evaluate_message_precision(row, 'developer'), axis=1)
    sample_df['LLM Precision'] = sample_df.apply(lambda row: evaluate_message_precision(row, 'llm'), axis=1)
    sample_df['Rectifier Precision'] = sample_df.apply(lambda row: evaluate_message_precision(row, 'rectifier'), axis=1)
    
    # Calculate hit rates (percentage of highly precise messages)
    results = {
        'overall': {
            'developer': (sample_df['Developer Precision'] == 2).mean() * 100,
            'llm': (sample_df['LLM Precision'] == 2).mean() * 100,
            'rectifier': (sample_df['Rectifier Precision'] == 2).mean() * 100
        },
        'single_file': {
            'developer': (sample_df[~sample_df['Is Multi-file']]['Developer Precision'] == 2).mean() * 100,
            'llm': (sample_df[~sample_df['Is Multi-file']]['LLM Precision'] == 2).mean() * 100,
            'rectifier': (sample_df[~sample_df['Is Multi-file']]['Rectifier Precision'] == 2).mean() * 100
        },
        'multi_file': {
            'developer': (sample_df[sample_df['Is Multi-file']]['Developer Precision'] == 2).mean() * 100,
            'llm': (sample_df[sample_df['Is Multi-file']]['LLM Precision'] == 2).mean() * 100,
            'rectifier': (sample_df[sample_df['Is Multi-file']]['Rectifier Precision'] == 2).mean() * 100
        }
    }
    
    # Calculate by commit type
    for commit_type in sample_df['Commit Type'].unique():
        type_df = sample_df[sample_df['Commit Type'] == commit_type]
        if len(type_df) > 0:  # Avoid division by zero
            results[commit_type.lower()] = {
                'developer': (type_df['Developer Precision'] == 2).mean() * 100,
                'llm': (type_df['LLM Precision'] == 2).mean() * 100,
                'rectifier': (type_df['Rectifier Precision'] == 2).mean() * 100
            }
    
    # Calculate improvement percentages
    improvements = {
        'overall': results['overall']['rectifier'] - results['overall']['llm'],
        'single_file': results['single_file']['rectifier'] - results['single_file']['llm'],
        'multi_file': results['multi_file']['rectifier'] - results['multi_file']['llm']
    }
    
    for commit_type in [ct.lower() for ct in sample_df['Commit Type'].unique()]:
        if commit_type in results:
            improvements[commit_type] = results[commit_type]['rectifier'] - results[commit_type]['llm']
    
    return {
        'sample_df': sample_df,
        'hit_rates': results,
        'improvements': improvements
    }

def generate_visualizations(analysis_results):
    """Generate visualizations of the analysis results."""
    print("Generating visualizations...")
    
    hit_rates = analysis_results['hit_rates']
    
    # Prepare data for bar chart
    categories = ['Overall', 'Single-file', 'Multi-file']
    # Add commit types if available
    for key in hit_rates.keys():
        if key not in ['overall', 'single_file', 'multi_file']:
            categories.append(key.capitalize())
    
    developer_rates = [hit_rates.get('overall', {}).get('developer', 0),
                       hit_rates.get('single_file', {}).get('developer', 0),
                       hit_rates.get('multi_file', {}).get('developer', 0)]
    
    llm_rates = [hit_rates.get('overall', {}).get('llm', 0),
                hit_rates.get('single_file', {}).get('llm', 0),
                hit_rates.get('multi_file', {}).get('llm', 0)]
    
    rectifier_rates = [hit_rates.get('overall', {}).get('rectifier', 0),
                      hit_rates.get('single_file', {}).get('rectifier', 0),
                      hit_rates.get('multi_file', {}).get('rectifier', 0)]
    
    # Add commit type rates
    for key in hit_rates.keys():
        if key not in ['overall', 'single_file', 'multi_file']:
            developer_rates.append(hit_rates[key].get('developer', 0))
            llm_rates.append(hit_rates[key].get('llm', 0))
            rectifier_rates.append(hit_rates[key].get('rectifier', 0))
    
    # Ensure all rates are float values (handle NaN and None)
    developer_rates = [float(rate) if rate is not None else 0 for rate in developer_rates]
    llm_rates = [float(rate) if rate is not None else 0 for rate in llm_rates]
    rectifier_rates = [float(rate) if rate is not None else 0 for rate in rectifier_rates]
    
    # Create bar chart
    x = np.arange(len(categories))
    width = 0.25
    
    fig, ax = plt.subplots(figsize=(12, 8))
    rects1 = ax.bar(x - width, developer_rates, width, label='Developer', color='blue')
    rects2 = ax.bar(x, llm_rates, width, label='LLM', color='orange')
    rects3 = ax.bar(x + width, rectifier_rates, width, label='Rectifier', color='green')
    
    # Add labels and title
    ax.set_ylabel('Hit Rate (%)')
    ax.set_title('Message Precision Hit Rate by Category')
    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=45, ha='right')
    ax.legend()
    
    # Add value labels on bars
    def autolabel(rects):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.1f}',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom')
    
    autolabel(rects1)
    autolabel(rects2)
    autolabel(rects3)
    
    fig.tight_layout()
    
    # Save the figure
    plt.savefig(f"{OUTPUT_DIR}/precision_comparison.png", dpi=300)
    print(f"Saved visualization to {OUTPUT_DIR}/precision_comparison.png")
    
    # Create TikZ code for the paper
    with open(f"{OUTPUT_DIR}/precision_tikz.tex", 'w') as f:
        f.write("% Precision comparison TikZ code\n")
        f.write("\\begin{figure}[h]\n")
        f.write("\\centering\n")
        f.write("\\begin{tikzpicture}\n")
        f.write("\\begin{axis}[\n")
        f.write("    ybar,\n")
        f.write("    bar width=30pt,\n")
        f.write("    width=0.85\\textwidth,\n")
        f.write("    height=7cm,\n")
        f.write("    symbolic x coords={" + ", ".join(categories) + "},\n")
        f.write("    xtick=data,\n")
        f.write("    xticklabel style={rotate=45, anchor=east},\n")
        f.write("    ylabel={\\% Hit Rate (Precision)},\n")
        f.write("    ymin=0,\n")
        f.write("    ymax=100,\n")
        f.write("    legend style={at={(0.5,1.05)}, anchor=south, legend columns=3},\n")
        f.write("    ylabel near ticks,\n")
        f.write("    nodes near coords,\n")
        f.write("    nodes near coords align={vertical},\n")
        f.write("    enlarge x limits=0.2,\n")
        f.write("    grid=major,\n")
        f.write("    grid style={dashed,gray!30}\n")
        f.write("]\n")
        
        # Developer data
        f.write("\\addplot[fill=blue!60] coordinates {\n")
        for i, category in enumerate(categories):
            f.write(f"    ({category}, {developer_rates[i]:.1f})\n")
        f.write("};\n")
        
        # LLM data
        f.write("\\addplot[fill=orange!70] coordinates {\n")
        for i, category in enumerate(categories):
            f.write(f"    ({category}, {llm_rates[i]:.1f})\n")
        f.write("};\n")
        
        # Rectifier data
        f.write("\\addplot[fill=green!60] coordinates {\n")
        for i, category in enumerate(categories):
            f.write(f"    ({category}, {rectifier_rates[i]:.1f})\n")
        f.write("};\n")
        
        f.write("\\legend{Developer, LLM, Rectifier}\n")
        f.write("\\end{axis}\n")
        f.write("\\end{tikzpicture}\n")
        f.write("\\caption{Precision comparison (hit rate) across Developer, LLM and Rectifier approaches}\n")
        f.write("\\label{fig:precision-comparison}\n")
        f.write("\\end{figure}\n")
    
    print(f"Generated TikZ code in {OUTPUT_DIR}/precision_tikz.tex")
    
    # Save detailed results as CSV
    analysis_results['sample_df'].to_csv(f"{OUTPUT_DIR}/detailed_analysis.csv", index=False)
    print(f"Saved detailed analysis to {OUTPUT_DIR}/detailed_analysis.csv")
    
    # Generate results summary
    with open(f"{OUTPUT_DIR}/results_summary.txt", 'w') as f:
        f.write("=== Message Precision Hit Rates ===\n\n")
        
        # Overall results
        f.write("Overall Hit Rates:\n")
        f.write(f"  Developer: {hit_rates['overall']['developer']:.1f}%\n")
        f.write(f"  LLM: {hit_rates['overall']['llm']:.1f}%\n")
        f.write(f"  Rectifier: {hit_rates['overall']['rectifier']:.1f}%\n")
        f.write(f"  Improvement (Rectifier over LLM): +{analysis_results['improvements']['overall']:.1f}%\n\n")
        
        # Single-file vs Multi-file
        f.write("Single-file Commits:\n")
        f.write(f"  Developer: {hit_rates['single_file']['developer']:.1f}%\n")
        f.write(f"  LLM: {hit_rates['single_file']['llm']:.1f}%\n")
        f.write(f"  Rectifier: {hit_rates['single_file']['rectifier']:.1f}%\n\n")
        
        f.write("Multi-file Commits:\n")
        f.write(f"  Developer: {hit_rates['multi_file']['developer']:.1f}%\n")
        f.write(f"  LLM: {hit_rates['multi_file']['llm']:.1f}%\n")
        f.write(f"  Rectifier: {hit_rates['multi_file']['rectifier']:.1f}%\n\n")
        
        # By commit type
        f.write("=== Hit Rates by Commit Type ===\n\n")
        for key in hit_rates.keys():
            if key not in ['overall', 'single_file', 'multi_file']:
                f.write(f"{key.capitalize()} Commits:\n")
                f.write(f"  Developer: {hit_rates[key]['developer']:.1f}%\n")
                f.write(f"  LLM: {hit_rates[key]['llm']:.1f}%\n")
                f.write(f"  Rectifier: {hit_rates[key]['rectifier']:.1f}%\n")
                f.write(f"  Improvement: +{analysis_results['improvements'][key]:.1f}%\n\n")
    
    print(f"Saved results summary to {OUTPUT_DIR}/results_summary.txt")

def main():
    """Main function to orchestrate the analysis."""
    print("Starting commit message analysis...")
    
    # Load data
    df = load_and_prepare_data()
    
    # Sample commits for detailed analysis
    sample_df = sample_commits(df)
    
    # Analyze commits
    analysis_results = analyze_commits(df, sample_df)
    
    # Generate visualizations
    generate_visualizations(analysis_results)
    
    print("\nAnalysis complete!")
    print(f"Results saved to {OUTPUT_DIR}/ directory")
    
    # Print key findings
    hit_rates = analysis_results['hit_rates']
    improvements = analysis_results['improvements']
    
    print("\n=== Key Findings ===")
    print(f"Developer message precision: {hit_rates['overall']['developer']:.1f}%")
    print(f"LLM message precision: {hit_rates['overall']['llm']:.1f}%")
    print(f"Rectifier message precision: {hit_rates['overall']['rectifier']:.1f}%")
    print(f"Overall improvement from rectifier: +{improvements['overall']:.1f}%")
    
    # Most improved category
    if improvements:
        best_category = max(improvements, key=improvements.get)
        if best_category not in ['overall', 'single_file', 'multi_file']:
            print(f"Most improved commit type: {best_category.capitalize()} (+{improvements[best_category]:.1f}%)")

if __name__ == "__main__":
    main()