# Linode Transfer Aggregator

A Python script that aggregates network transfer data for all Linodes on your account, grouped by instance type.

## Prerequisites

- Python 3.7+
- A Linode account with API access
- A Linode Personal Access Token with `linodes:read_only` scope

## Installation

1. Clone or download this repository:
   ```bash
   git clone <repository-url>
   cd transfer-aggregator
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Set your Linode API token as an environment variable:

```bash
export LINODE_API_TOKEN='your-token-here'
```

You can generate a Personal Access Token in the [Linode Cloud Manager](https://cloud.linode.com/profile/tokens). The token only needs the `linodes:read_only` scope.

## Usage

```bash
python transfer_aggregator.py [OPTIONS]
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--year YEAR` | Year to query | Current year |
| `--month MONTH` | Month to query (1-12) | Current month |
| `--verbose`, `-v` | Show per-Linode breakdown within each instance type | Off |

### Examples

**Get transfer data for the current month:**
```bash
python transfer_aggregator.py
```

**Get transfer data for a specific month:**
```bash
python transfer_aggregator.py --year 2024 --month 11
```

**Get detailed breakdown showing individual Linodes:**
```bash
python transfer_aggregator.py --verbose
```

## Output

The script produces a summary like this:

```
Fetching all Linodes on account...
Found 5 Linode(s)

Fetching transfer data for 2024-11...

  web-server-1 (g6-standard-2): 45.23 GB
  web-server-2 (g6-standard-2): 38.91 GB
  database (g6-dedicated-4): 12.05 GB
  cache-node (g6-nanode-1): 2.14 GB
  dev-box (g6-nanode-1): 0.89 GB

======================================================================
TRANSFER SUMMARY BY INSTANCE TYPE - 2024-11
======================================================================

g6-standard-2:
  Instances:      2
  Inbound:        24.50 GB
  Outbound:       59.64 GB
  Total Transfer: 84.14 GB

g6-dedicated-4:
  Instances:      1
  Inbound:        5.20 GB
  Outbound:       6.85 GB
  Total Transfer: 12.05 GB

g6-nanode-1:
  Instances:      2
  Inbound:        1.02 GB
  Outbound:       2.01 GB
  Total Transfer: 3.03 GB

----------------------------------------------------------------------
GRAND TOTAL:
  Total Instances: 5
  Total Inbound:   30.72 GB
  Total Outbound:  68.50 GB
  Total Transfer:  99.22 GB
======================================================================
```

## API Reference

This script uses the Linode API endpoint:
- [GET /linode/instances/{linodeId}/transfer/{year}/{month}](https://techdocs.akamai.com/linode-api/reference/get-linode-transfer-by-year-month)

## License

MIT
