import matplotlib.pyplot as plt
import pandas as pd
import os
import numpy as np

# Make sure the figures directory exists
os.makedirs('figures', exist_ok=True)

# Read the file discrepancy stats
stats_df = pd.read_csv('../file_discrepancy_stats.csv')

# Create a horizontal bar chart for discrepancy percentages
plt.figure(figsize=(12, 6))

# Sort categories by percentage
sorted_stats = stats_df.sort_values('Discrepancy_Percentage', ascending=True)

# Create horizontal bar chart
bars = plt.barh(sorted_stats['file_category'], sorted_stats['Discrepancy_Percentage'], color='teal')

# Add percentage labels on the bars
for i, bar in enumerate(bars):
    width = bar.get_width()
    plt.text(width + 1, bar.get_y() + bar.get_height()/2, 
             f"{width}%", 
             ha='left', va='center', fontsize=12)

plt.xlabel('Percentage of Files with Discrepancies (%)')
plt.title('Percentage of Diff Discrepancies by File Type', fontsize=14)
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.xlim(0, 100)  # Set x-axis limits from 0 to 100%

# Add counts as annotations
for i, (_, row) in enumerate(sorted_stats.iterrows()):
    plt.text(5, i, f"({int(row['Yes'])}/{int(row['Total'])})", 
             color='white', fontweight='bold', va='center')

plt.tight_layout()
plt.savefig('figures/discrepancy_percentage.png', dpi=300)
plt.close()

# Create a pie chart for distribution of discrepancies
plt.figure(figsize=(10, 8))
explode = (0.1, 0, 0, 0)  # Explode the 1st slice (Source Code)
plt.pie(sorted_stats['Yes'], 
        labels=sorted_stats['file_category'], 
        autopct='%1.1f%%',
        explode=explode,
        shadow=True, 
        startangle=90,
        colors=['#ff9999','#66b3ff','#99ff99','#ffcc99'])
plt.axis('equal')
plt.title('Distribution of Diff Discrepancies by File Type', fontsize=14)
plt.savefig('figures/discrepancy_distribution.png', dpi=300)
plt.close()

# Create a stacked bar chart showing discrepancies vs non-discrepancies
plt.figure(figsize=(12, 6))
ind = np.arange(len(stats_df))
width = 0.35

# Create the bars
p1 = plt.bar(ind, stats_df['No'], width, color='#4CAF50', label='No Discrepancy')
p2 = plt.bar(ind, stats_df['Yes'], width, bottom=stats_df['No'], color='#F44336', label='Discrepancy')

# Add labels, title, etc.
plt.ylabel('Number of Files')
plt.title('Discrepancies by File Type')
plt.xticks(ind, stats_df['file_category'])
plt.legend()

# Add numbers on bars
for i, (_, row) in enumerate(stats_df.iterrows()):
    # Add label for No Discrepancy (only if value is significant)
    if row['No'] > 5:
        plt.text(i, row['No']/2, str(int(row['No'])), 
                ha='center', va='center', color='white', fontweight='bold')
    
    # Add label for Discrepancy (only if value is significant)
    if row['Yes'] > 5:
        plt.text(i, row['No'] + row['Yes']/2, str(int(row['Yes'])), 
                ha='center', va='center', color='white', fontweight='bold')

plt.tight_layout()
plt.savefig('figures/stacked_discrepancy.png', dpi=300)
plt.close()

print("Visualizations saved to the figures directory.")
