#!/usr/bin/env python3
"""
Google Cloud Storage Uploader for Weather Data Parquet Files

Uploads .parquet files to a GCS bucket. Files are publicly readable.

Usage:
    python3 gcs_upload.py           # Upload all parquet files
    python3 gcs_upload.py --list    # List files in bucket
"""

import os
import glob
import argparse
from google.cloud import storage

# =============================================================================
# CONFIGURATION
# =============================================================================

SERVICE_ACCOUNT_FILE = '/home/randre/Code/ambient_tools/weatherdata-481423-67af7de3d6b8.json'
PARQUET_DIR = '/home/randre/Code/ambient_tools/data'
BUCKET_NAME = 'weatherdata-parquet-randre'

# =============================================================================
# SCRIPT
# =============================================================================

def get_storage_client():
    """Create authenticated GCS client."""
    return storage.Client.from_service_account_json(SERVICE_ACCOUNT_FILE)


def list_bucket_files(client, bucket_name):
    """List all files in the bucket."""
    bucket = client.bucket(bucket_name)
    blobs = bucket.list_blobs()
    
    files = []
    for blob in blobs:
        files.append({
            'name': blob.name,
            'size': blob.size,
            'updated': blob.updated,
            'url': f'https://storage.googleapis.com/{bucket_name}/{blob.name}'
        })
    return files


def upload_file(client, bucket_name, local_path):
    """Upload a single file to GCS. Returns the public URL."""
    bucket = client.bucket(bucket_name)
    filename = os.path.basename(local_path)
    blob = bucket.blob(filename)
    
    # Check if file exists and compare sizes
    if blob.exists():
        blob.reload()
        local_size = os.path.getsize(local_path)
        if blob.size == local_size:
            print(f"  Skipped (unchanged): {filename}")
            return f'https://storage.googleapis.com/{bucket_name}/{filename}'
    
    # Upload the file
    blob.upload_from_filename(local_path)
    print(f"  Uploaded: {filename}")
    
    return f'https://storage.googleapis.com/{bucket_name}/{filename}'


def main():
    parser = argparse.ArgumentParser(description='Upload parquet files to GCS')
    parser.add_argument('--list', action='store_true', help='List files in bucket')
    args = parser.parse_args()
    
    print("=" * 60)
    print("GCS Weather Data Uploader")
    print("=" * 60)
    print(f"\nBucket: {BUCKET_NAME}")
    
    # Connect to GCS
    print("\nConnecting to Google Cloud Storage...")
    client = get_storage_client()
    
    # List mode
    if args.list:
        print("\nFiles in bucket:")
        files = list_bucket_files(client, BUCKET_NAME)
        if not files:
            print("  (empty)")
        for f in files:
            size_kb = f['size'] / 1024
            print(f"  - {f['name']} ({size_kb:.1f} KB)")
            print(f"    {f['url']}")
        return
    
    # Upload mode
    parquet_pattern = os.path.join(PARQUET_DIR, '*.parquet')
    parquet_files = sorted(glob.glob(parquet_pattern))
    
    if not parquet_files:
        print(f"\nNo .parquet files found in {PARQUET_DIR}")
        return
    
    print(f"\nFound {len(parquet_files)} parquet file(s)")
    print("\nUploading...")
    
    uploaded = []
    for local_path in parquet_files:
        url = upload_file(client, BUCKET_NAME, local_path)
        uploaded.append({
            'name': os.path.basename(local_path),
            'url': url
        })
    
    # Summary
    print("\n" + "=" * 60)
    print("COMPLETE")
    print("=" * 60)
    print(f"\nPublic URLs:")
    for f in uploaded:
        print(f"  {f['url']}")
    
    print(f"\nTo read in Python (no credentials needed):")
    print(f"  import pandas as pd")
    print(f"  df = pd.read_parquet('https://storage.googleapis.com/{BUCKET_NAME}/{uploaded[0]['name']}')")


if __name__ == '__main__':
    main()
