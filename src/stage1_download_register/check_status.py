#!/usr/bin/env python3
"""
Hemilineage Processing Status Monitor with Separate Status Tracking

This script provides status information about hemilineage processing progress
for both whole neuron and CBF processing.

Status codes:
- 0: Not started
- 1: Completed
- -1: Error

Usage:
    python check_status_v2.py [options]

Example:
    python check_status_v2.py --batch 0
    python check_status_v2.py --summary
    python check_status_v2.py --errors
"""

import argparse
import pandas as pd
import sys
from pathlib import Path
from collections import Counter

DEFAULT_CSV = str(Path(__file__).resolve().parent.parent / "data" / "stage1_status_summary.csv")


def load_summary(csv_file=DEFAULT_CSV):
    """Load the hemileage summary from CSV file."""
    try:
        df = pd.read_csv(csv_file)
        
        # Check if required columns exist
        required_columns = ['status_whole_neuron', 'status_cbf']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print(f"Error: Missing required columns in CSV: {missing_columns}")
            print("Expected columns: status_whole_neuron, status_cbf")
            sys.exit(1)
        
        return df
    except FileNotFoundError:
        print(f"Error: CSV file {csv_file} not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error loading CSV file: {e}")
        sys.exit(1)


def print_overall_summary(df):
    """Print overall processing status summary."""
    wn_counts = Counter(df['status_whole_neuron'])
    cbf_counts = Counter(df['status_cbf'])
    total = len(df)
    
    print("=== Overall Processing Status ===")
    print(f"Total hemilineages: {total}")
    print()
    
    print("Whole Neuron Processing:")
    print(f"  Not started (0): {wn_counts.get(0, 0)} ({wn_counts.get(0, 0)/total*100:.1f}%)")
    print(f"  Completed (1): {wn_counts.get(1, 0)} ({wn_counts.get(1, 0)/total*100:.1f}%)")
    print(f"  Error (-1): {wn_counts.get(-1, 0)} ({wn_counts.get(-1, 0)/total*100:.1f}%)")
    print()
    
    print("CBF Processing:")
    print(f"  Not started (0): {cbf_counts.get(0, 0)} ({cbf_counts.get(0, 0)/total*100:.1f}%)")
    print(f"  Completed (1): {cbf_counts.get(1, 0)} ({cbf_counts.get(1, 0)/total*100:.1f}%)")
    print(f"  Error (-1): {cbf_counts.get(-1, 0)} ({cbf_counts.get(-1, 0)/total*100:.1f}%)")
    print()


def print_batch_summary(df):
    """Print processing status summary by batch."""
    print("=== Status by Batch ===")
    
    # Whole neuron summary
    print("Whole Neuron Processing by Batch:")
    wn_batch_summary = df.groupby(['batches', 'status_whole_neuron']).size().unstack(fill_value=0)
    
    # Ensure all status columns exist
    for status in [-1, 0, 1]:
        if status not in wn_batch_summary.columns:
            wn_batch_summary[status] = 0
    
    wn_batch_summary = wn_batch_summary[[-1, 0, 1]]  # Reorder columns
    wn_batch_summary.columns = ['Error', 'Not Started', 'Completed']
    wn_batch_summary['Total'] = wn_batch_summary.sum(axis=1)
    wn_batch_summary['% Complete'] = (wn_batch_summary['Completed'] / wn_batch_summary['Total'] * 100).round(1)
    
    print(wn_batch_summary)
    print()
    
    # CBF summary
    print("CBF Processing by Batch:")
    cbf_batch_summary = df.groupby(['batches', 'status_cbf']).size().unstack(fill_value=0)
    
    # Ensure all status columns exist
    for status in [-1, 0, 1]:
        if status not in cbf_batch_summary.columns:
            cbf_batch_summary[status] = 0
    
    cbf_batch_summary = cbf_batch_summary[[-1, 0, 1]]  # Reorder columns
    cbf_batch_summary.columns = ['Error', 'Not Started', 'Completed']
    cbf_batch_summary['Total'] = cbf_batch_summary.sum(axis=1)
    cbf_batch_summary['% Complete'] = (cbf_batch_summary['Completed'] / cbf_batch_summary['Total'] * 100).round(1)
    
    print(cbf_batch_summary)
    print()


def print_batch_details(df, batch_number):
    """Print detailed status for a specific batch."""
    batch_df = df[df['batches'] == batch_number]
    
    if len(batch_df) == 0:
        print(f"No hemilineages found for batch {batch_number}")
        return
    
    print(f"=== Batch {batch_number} Details ===")
    print(f"Total hemilineages: {len(batch_df)}")
    print()
    
    status_names = {-1: 'Error', 0: 'Not Started', 1: 'Completed'}
    
    # Whole neuron details
    print("Whole Neuron Processing:")
    for status in [-1, 0, 1]:
        status_df = batch_df[batch_df['status_whole_neuron'] == status]
        if len(status_df) > 0:
            print(f"  {status_names[status]} ({len(status_df)}):")
            for _, row in status_df.iterrows():
                print(f"    - {row['ito_lee_hemilineage']} ({row['ito_lee_lineage']})")
    print()
    
    # CBF details
    print("CBF Processing:")
    for status in [-1, 0, 1]:
        status_df = batch_df[batch_df['status_cbf'] == status]
        if len(status_df) > 0:
            print(f"  {status_names[status]} ({len(status_df)}):")
            for _, row in status_df.iterrows():
                print(f"    - {row['ito_lee_hemilineage']} ({row['ito_lee_lineage']})")
    print()


def print_errors(df):
    """Print hemilineages with error status."""
    wn_errors = df[df['status_whole_neuron'] == -1]
    cbf_errors = df[df['status_cbf'] == -1]
    
    if len(wn_errors) == 0 and len(cbf_errors) == 0:
        print("No errors found in processing")
        return
    
    print("=== Processing Errors ===")
    
    if len(wn_errors) > 0:
        print("Whole Neuron Processing Errors:")
        for _, row in wn_errors.iterrows():
            print(f"  Batch {row['batches']}: {row['ito_lee_hemilineage']} ({row['ito_lee_lineage']})")
        print()
    
    if len(cbf_errors) > 0:
        print("CBF Processing Errors:")
        for _, row in cbf_errors.iterrows():
            print(f"  Batch {row['batches']}: {row['ito_lee_hemilineage']} ({row['ito_lee_lineage']})")
        print()


def print_progress_comparison(df):
    """Print comparison between whole neuron and CBF progress."""
    print("=== Progress Comparison ===")
    
    # Count by status combinations
    status_combo = df.groupby(['status_whole_neuron', 'status_cbf']).size()
    
    print("Status combinations (whole_neuron, cbf):")
    for (wn_status, cbf_status), count in status_combo.items():
        wn_name = {-1: 'Error', 0: 'Not Started', 1: 'Completed'}[wn_status]
        cbf_name = {-1: 'Error', 0: 'Not Started', 1: 'Completed'}[cbf_status]
        print(f"  ({wn_name}, {cbf_name}): {count}")
    print()
    
    # Both completed
    both_completed = len(df[(df['status_whole_neuron'] == 1) & (df['status_cbf'] == 1)])
    print(f"Both whole neuron and CBF completed: {both_completed}/{len(df)} ({both_completed/len(df)*100:.1f}%)")
    
    # Either has errors
    any_errors = len(df[(df['status_whole_neuron'] == -1) | (df['status_cbf'] == -1)])
    print(f"Any processing errors: {any_errors}/{len(df)} ({any_errors/len(df)*100:.1f}%)")
    print()


def main():
    """Main function to display status information."""
    parser = argparse.ArgumentParser(description='Check hemilineage processing status with separate tracking')
    
    parser.add_argument('--csv', default=DEFAULT_CSV, 
                       help='Path to Stage 1 status summary CSV file (default: src/data/stage1_status_summary.csv)')
    parser.add_argument('--batch', type=int, 
                       help='Show detailed status for specific batch')
    parser.add_argument('--summary', action='store_true',
                       help='Show overall summary only')
    parser.add_argument('--errors', action='store_true',
                       help='Show only processing errors')
    parser.add_argument('--comparison', action='store_true',
                       help='Show progress comparison between whole neuron and CBF')
    
    args = parser.parse_args()
    
    # Load data
    df = load_summary(args.csv)
    
    if args.errors:
        print_errors(df)
    elif args.comparison:
        print_progress_comparison(df)
    elif args.summary:
        print_overall_summary(df)
    elif args.batch is not None:
        print_batch_details(df, args.batch)
    else:
        # Default: show everything
        print_overall_summary(df)
        print_batch_summary(df)
        print_errors(df)
        print_progress_comparison(df)


if __name__ == '__main__':
    main()
