import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import os
import json

# Create figures directory if it doesn't exist
os.makedirs('figures', exist_ok=True)

# Read the dataset
try:
    data = pd.read_csv("../consolidated_dataset.csv")
    
    # Function to check if there's a discrepancy
    def check_discrepancy(row):
        try:
            diff_hist = json.loads(row['diff_hist'])
            diff_myers = row['diff_myers']
            
            if (not diff_myers and diff_hist.get('added') or diff_hist.get('deleted')) or \
               (diff_myers and not (diff_hist.get('added') or diff_hist.get('deleted'))):
                return 'Yes'
                
            if diff_myers:
                reconstructed_diff = []
                for line in diff_hist.get('added', []):
                    if line not in reconstructed_diff:
                        reconstructed_diff.append(f"+{line[1]}")
                for line in diff_hist.get('deleted', []):
                    if line not in reconstructed_diff:
                        reconstructed_diff.append(f"-{line[1]}")
                
                if (len(reconstructed_diff) > 0) != (len(diff_myers.strip()) > 0):
                    return 'Yes'
                    
            return 'No'
        except Exception as e:
            return 'Yes'
    
    # Apply the function to create a new 'Discrepancy' column
    data['Discrepancy'] = data.apply(check_discrepancy, axis=1)
    
    # Function to categorize file types
    def categorize_file(file_path):
        if pd.isna(file_path) or file_path == '':
            return "Unknown"
        
        file_path = str(file_path).lower()
        file_name = os.path.basename(file_path)
        
        if 'readme' in file_name:
            return "README"
        elif 'license' in file_name:
            return "LICENSE"
        elif '/test/' in file_path or '/tests/' in file_path or file_name.startswith('test_') or '_test' in file_name:
            return "Test Code"
        
        code_extensions = ['.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.c', '.cpp', '.h', '.hpp', '.cs', '.go', '.rb', '.php']
        if any(file_path.endswith(ext) for ext in code_extensions):
            return "Source Code"
            
        documentation_extensions = ['.md', '.txt', '.rst', '.adoc', '.tex']
        if any(file_path.endswith(ext) for ext in documentation_extensions):
            return "Documentation"
        
        if '.git' in file_path:
            return "Git Config"
            
        return "Other"
    
    # Categorize files
    data['file_category'] = data['new_file_path'].apply(categorize_file)
    
    # Create statistics by repository
    repo_stats = pd.DataFrame()
    for repo in ["electron", "angular", "react"]:
        repo_data = data[data['commit_message'].str.contains(repo, case=False, na=False)]
        if len(repo_data) > 0:
            discrepancy_count = (repo_data['Discrepancy'] == 'Yes').sum()
            total_count = len(repo_data)
            repo_stats.loc[repo, 'Discrepancy Count'] = discrepancy_count
            repo_stats.loc[repo, 'Total Files'] = total_count
            repo_stats.loc[repo, 'Discrepancy %'] = (discrepancy_count / total_count) * 100
    
    # 1. Create a stacked bar chart showing discrepancy distribution by repository and file type
    plt.figure(figsize=(10, 6))
    
    # Get counts for each repository and file type
    repo_file_stats = pd.DataFrame()
    for repo in ["electron", "angular", "react"]:
        repo_data = data[data['commit_message'].str.contains(repo, case=False, na=False)]
        if len(repo_data) > 0:
            for category in ["Source Code", "Test Code", "README", "Documentation", "Other"]:
                category_data = repo_data[repo_data['file_category'] == category]
                discrepancy_count = (category_data['Discrepancy'] == 'Yes').sum()
                total_count = len(category_data)
                repo_file_stats.loc[f"{repo}_{category}", 'Repository'] = repo
                repo_file_stats.loc[f"{repo}_{category}", 'File Type'] = category
                repo_file_stats.loc[f"{repo}_{category}", 'With Discrepancy'] = discrepancy_count
                repo_file_stats.loc[f"{repo}_{category}", 'Without Discrepancy'] = total_count - discrepancy_count
    
    # Pivot for stacked bar chart
    if not repo_file_stats.empty:
        pivot_data = repo_file_stats.pivot(index='Repository', columns='File Type', values='With Discrepancy')
        pivot_data.fillna(0, inplace=True)
        
        # Plot stacked bar chart
        ax = pivot_data.plot(kind='bar', stacked=True, figsize=(12, 7), 
                             colormap='viridis', 
                             edgecolor='black', 
                             linewidth=1)
        
        plt.title('Discrepancies by Repository and File Type', fontsize=16)
        plt.xlabel('Repository', fontsize=14)
        plt.ylabel('Number of Discrepancies', fontsize=14)
        plt.xticks(rotation=0, fontsize=12)
        plt.yticks(fontsize=12)
        plt.legend(title='File Type', bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        
        # Add value labels on bars
        for container in ax.containers:
            ax.bar_label(container, label_type='center', fmt='%d')
        
        plt.savefig('figures/stacked_discrepancy.png', dpi=300, bbox_inches='tight')
    
    # 2. Create a heatmap of discrepancy rates by file type and repository
    plt.figure(figsize=(10, 8))
    
    # Calculate percentages for heatmap
    heatmap_data = pd.DataFrame()
    for repo in ["electron", "angular", "react"]:
        repo_data = data[data['commit_message'].str.contains(repo, case=False, na=False)]
        if len(repo_data) > 0:
            for category in ["Source Code", "Test Code", "README", "Documentation", "LICENSE", "Other"]:
                category_data = repo_data[repo_data['file_category'] == category]
                if len(category_data) > 0:
                    discrepancy_pct = (category_data['Discrepancy'] == 'Yes').sum() / len(category_data) * 100
                    heatmap_data.loc[category, repo] = discrepancy_pct
                else:
                    heatmap_data.loc[category, repo] = 0
    
    # Create heatmap if we have data
    if not heatmap_data.empty:
        sns.heatmap(heatmap_data, annot=True, cmap='YlOrRd', fmt='.1f', 
                    linewidths=.5, cbar_kws={'label': 'Discrepancy %'})
        plt.title('Discrepancy Rates (%) by File Type and Repository', fontsize=16)
        plt.xlabel('Repository', fontsize=14)
        plt.ylabel('File Type', fontsize=14)
        plt.tight_layout()
        plt.savefig('figures/discrepancy_heatmap.png', dpi=300, bbox_inches='tight')
    
    # 3. Line graph showing file types that cause most discrepancies
    plt.figure(figsize=(12, 6))
    
    # Get file categories and extensions
    data['file_extension'] = data['new_file_path'].str.split('.').str[-1].replace('', np.nan)
    
    # Group by extension and calculate discrepancy rate
    ext_stats = data.groupby('file_extension').agg(
        discrepancy_count=('Discrepancy', lambda x: (x == 'Yes').sum()),
        total_count=('Discrepancy', 'count')
    )
    ext_stats['discrepancy_rate'] = ext_stats['discrepancy_count'] / ext_stats['total_count'] * 100
    
    # Filter to only include extensions with at least 5 files
    ext_stats = ext_stats[ext_stats['total_count'] >= 5]
    
    # Sort by discrepancy rate and get top 10
    top_extensions = ext_stats.sort_values('discrepancy_rate', ascending=False).head(10)
    
    # Plot bar chart
    plt.figure(figsize=(12, 6))
    bars = plt.bar(top_extensions.index, top_extensions['discrepancy_rate'], color='skyblue', edgecolor='black')
    
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 1,
                 f'{height:.1f}%', ha='center', va='bottom')
    
    plt.title('Top 10 File Extensions with Highest Discrepancy Rates', fontsize=16)
    plt.xlabel('File Extension', fontsize=14)
    plt.ylabel('Discrepancy Rate (%)', fontsize=14)
    plt.xticks(rotation=45)
    plt.ylim(0, 100)
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig('figures/extension_discrepancy.png', dpi=300, bbox_inches='tight')
    
    print("Successfully generated additional figures")
    
except Exception as e:
    print(f"Error generating figures: {e}")
