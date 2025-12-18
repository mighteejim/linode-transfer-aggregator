#!/usr/bin/env python3
"""
Linode Transfer Aggregator

Aggregates network transfer data for all Linodes on an account by instance type.
Uses the Linode API: https://techdocs.akamai.com/linode-api/reference/get-linode-transfer-by-year-month
"""

import argparse
import os
import sys
from collections import defaultdict
from datetime import datetime

import requests

API_BASE_URL = "https://api.linode.com/v4"


def get_api_token():
    """Get API token from environment variable."""
    token = os.environ.get("LINODE_API_TOKEN")
    if not token:
        print("Error: LINODE_API_TOKEN environment variable is not set.")
        print("Set it with: export LINODE_API_TOKEN='your-token-here'")
        sys.exit(1)
    return token


def get_headers(token):
    """Return headers for API requests."""
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def get_all_linodes(token):
    """Fetch all Linodes on the account with pagination support."""
    linodes = []
    page = 1
    headers = get_headers(token)

    while True:
        response = requests.get(
            f"{API_BASE_URL}/linode/instances",
            headers=headers,
            params={"page": page, "page_size": 100},
        )
        response.raise_for_status()
        data = response.json()

        linodes.extend(data["data"])

        if page >= data["pages"]:
            break
        page += 1

    return linodes


def get_linode_transfer(token, linode_id, year, month):
    """Fetch transfer data for a specific Linode for a given year/month."""
    headers = get_headers(token)

    response = requests.get(
        f"{API_BASE_URL}/linode/instances/{linode_id}/transfer/{year}/{month}",
        headers=headers,
    )

    if response.status_code == 404:
        # Linode may not have existed during this period
        return None

    response.raise_for_status()
    return response.json()


def bytes_to_human_readable(bytes_value):
    """Convert bytes to human-readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB", "PB"]:
        if abs(bytes_value) < 1024.0:
            return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f} EB"


def aggregate_transfer_by_type(token, year, month):
    """Aggregate transfer data by instance type."""
    print(f"Fetching all Linodes on account...")
    linodes = get_all_linodes(token)
    print(f"Found {len(linodes)} Linode(s)\n")

    if not linodes:
        print("No Linodes found on this account.")
        return {}

    # Structure: {instance_type: {bytes_in, bytes_out, bytes_total, count}}
    aggregated = defaultdict(lambda: {
        "bytes_in": 0,
        "bytes_out": 0,
        "bytes_total": 0,
        "count": 0,
        "linodes": [],
    })

    print(f"Fetching transfer data for {year}-{month:02d}...\n")

    for linode in linodes:
        linode_id = linode["id"]
        linode_label = linode["label"]
        instance_type = linode["type"]

        transfer = get_linode_transfer(token, linode_id, year, month)

        if transfer is None:
            print(f"  {linode_label} ({instance_type}): No data for this period")
            continue

        bytes_in = transfer.get("bytes_in", 0) or 0
        bytes_out = transfer.get("bytes_out", 0) or 0
        bytes_total = bytes_in + bytes_out

        aggregated[instance_type]["bytes_in"] += bytes_in
        aggregated[instance_type]["bytes_out"] += bytes_out
        aggregated[instance_type]["bytes_total"] += bytes_total
        aggregated[instance_type]["count"] += 1
        aggregated[instance_type]["linodes"].append({
            "id": linode_id,
            "label": linode_label,
            "bytes_in": bytes_in,
            "bytes_out": bytes_out,
            "bytes_total": bytes_total,
        })

        print(f"  {linode_label} ({instance_type}): {bytes_to_human_readable(bytes_total)}")

    return dict(aggregated)


def print_summary(aggregated, year, month):
    """Print a summary of aggregated transfer data."""
    if not aggregated:
        return

    print("\n" + "=" * 70)
    print(f"TRANSFER SUMMARY BY INSTANCE TYPE - {year}-{month:02d}")
    print("=" * 70)

    total_in = 0
    total_out = 0
    total_all = 0
    total_count = 0

    # Sort by total transfer descending
    sorted_types = sorted(
        aggregated.items(),
        key=lambda x: x[1]["bytes_total"],
        reverse=True
    )

    for instance_type, data in sorted_types:
        print(f"\n{instance_type}:")
        print(f"  Instances:      {data['count']}")
        print(f"  Inbound:        {bytes_to_human_readable(data['bytes_in'])}")
        print(f"  Outbound:       {bytes_to_human_readable(data['bytes_out'])}")
        print(f"  Total Transfer: {bytes_to_human_readable(data['bytes_total'])}")

        total_in += data["bytes_in"]
        total_out += data["bytes_out"]
        total_all += data["bytes_total"]
        total_count += data["count"]

    print("\n" + "-" * 70)
    print("GRAND TOTAL:")
    print(f"  Total Instances: {total_count}")
    print(f"  Total Inbound:   {bytes_to_human_readable(total_in)}")
    print(f"  Total Outbound:  {bytes_to_human_readable(total_out)}")
    print(f"  Total Transfer:  {bytes_to_human_readable(total_all)}")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Aggregate Linode network transfer by instance type for a given month."
    )
    parser.add_argument(
        "--year",
        type=int,
        default=datetime.now().year,
        help="Year to query (default: current year)",
    )
    parser.add_argument(
        "--month",
        type=int,
        default=datetime.now().month,
        help="Month to query (1-12, default: current month)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show per-Linode breakdown within each instance type",
    )

    args = parser.parse_args()

    if not 1 <= args.month <= 12:
        print("Error: Month must be between 1 and 12")
        sys.exit(1)

    token = get_api_token()

    try:
        aggregated = aggregate_transfer_by_type(token, args.year, args.month)
        print_summary(aggregated, args.year, args.month)

        if args.verbose and aggregated:
            print("\n" + "=" * 70)
            print("DETAILED BREAKDOWN BY INSTANCE TYPE")
            print("=" * 70)

            for instance_type, data in sorted(aggregated.items()):
                print(f"\n{instance_type}:")
                sorted_linodes = sorted(
                    data["linodes"],
                    key=lambda x: x["bytes_total"],
                    reverse=True
                )
                for linode in sorted_linodes:
                    print(f"  - {linode['label']} (ID: {linode['id']}): "
                          f"{bytes_to_human_readable(linode['bytes_total'])}")

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        if e.response is not None:
            print(f"Response: {e.response.text}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
