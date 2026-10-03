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


def upload_file(bucket, existing, local_path):
    """Upload a file to GCS unless the bucket already has one of the same size.

    `existing` is a dict of {object name: size} built from a single
    list call, so no per-file requests are made for unchanged files.
    Returns (public_url, uploaded_bool).
    """
    filename = os.path.basename(local_path)
    url = f'https://storage.googleapis.com/{bucket.name}/{filename}'

    if existing.get(filename) == os.path.getsize(local_path):
        return url, False  # unchanged, no API call made

    bucket.blob(filename).upload_from_filename(local_path)
    print(f"  Uploaded: {filename}")
    return url, True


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
    
    bucket = client.bucket(BUCKET_NAME)
    # One list call returns every object's size; no per-file lookups
    existing = {b.name: b.size for b in client.list_blobs(BUCKET_NAME)}

    uploaded = []
    skipped = 0
    for local_path in parquet_files:
        url, did_upload = upload_file(bucket, existing, local_path)
        if not did_upload:
            skipped += 1
        uploaded.append({
            'name': os.path.basename(local_path),
            'url': url
        })
    print(f"  Skipped {skipped} unchanged file(s)")
    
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
