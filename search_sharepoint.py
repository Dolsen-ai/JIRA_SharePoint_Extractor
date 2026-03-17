#!/usr/bin/env python3
"""
search_sharepoint.py
--------------------
CLI tool for SharePoint site scanning, keyword search, and file inventory
using the Microsoft Graph API.

Usage examples
--------------
# List all SharePoint sites
python search_sharepoint.py sites

# Search for files containing "FSRT" across a specific site
python search_sharepoint.py search --site-id <SITE_ID> --keyword FSRT

# List all files in all document libraries for a site
python search_sharepoint.py inventory --site-id <SITE_ID>

# Download a specific file
python search_sharepoint.py download --drive-id <DRIVE_ID> --item-id <ITEM_ID> --output ./file.docx

Authentication
--------------
Set auth-related environment variables before running:

  SP_FEDERATED_TOKEN   — GitHub OIDC token  (workload_identity_federation)
  SP_CLIENT_SECRET     — Client secret      (client_credentials)
  SP_PRIVATE_KEY_PATH  — PEM key file path  (certificate)

The config file (default: SharePoint_Graph.json) controls tenant_id,
client_id, auth_mode, and other non-secret settings.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from sharepoint_client import SharePointClient, SharePointClientError


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_sites(client: SharePointClient, args: argparse.Namespace) -> None:
    """List all SharePoint sites."""
    sites = client.list_sites(search=args.search)
    if not sites:
        print("No sites found.")
        return
    print(f"Found {len(sites)} site(s):\n")
    for site in sites:
        print(f"  ID:          {site.get('id', 'N/A')}")
        print(f"  Display Name:{site.get('displayName', 'N/A')}")
        print(f"  URL:         {site.get('webUrl', 'N/A')}")
        print()


def cmd_search(client: SharePointClient, args: argparse.Namespace) -> None:
    """Search for files in a SharePoint site by keyword."""
    if not args.site_id:
        print("Error: --site-id is required for the 'search' command.", file=sys.stderr)
        sys.exit(1)
    results = client.search_files(
        site_id=args.site_id,
        keyword=args.keyword,
        max_results=args.max_results,
    )
    if not results:
        print(f"No files found matching '{args.keyword}'.")
        return
    print(f"Found {len(results)} file(s) matching '{args.keyword}':\n")
    for item in results:
        print(f"  Name:    {item.get('name', 'N/A')}")
        print(f"  URL:     {item.get('webUrl', 'N/A')}")
        print(f"  ID:      {item.get('id', 'N/A')}")
        modified = item.get("lastModifiedDateTime", "N/A")
        print(f"  Modified:{modified}")
        print()

    if args.output_json:
        _write_json(args.output_json, results)
        print(f"Results saved to {args.output_json}")


def cmd_inventory(client: SharePointClient, args: argparse.Namespace) -> None:
    """List all files across all document libraries for a site."""
    if not args.site_id:
        print("Error: --site-id is required for the 'inventory' command.", file=sys.stderr)
        sys.exit(1)
    drives = client.list_drives(site_id=args.site_id)
    all_items: list[dict] = []
    print(f"Scanning {len(drives)} document library/libraries...\n")
    for drive in drives:
        drive_id = drive["id"]
        drive_name = drive.get("name", drive_id)
        print(f"  Library: {drive_name}")
        items = client.list_drive_items(drive_id, recursive=args.recursive)
        print(f"    {len(items)} item(s)")
        for item in items:
            item["_libraryName"] = drive_name
        all_items.extend(items)

    print(f"\nTotal items: {len(all_items)}\n")
    for item in all_items:
        if "folder" in item:
            continue
        print(f"  [{item.get('_libraryName', '')}] {item.get('name', 'N/A')}"
              f"  —  {item.get('webUrl', 'N/A')}")

    if args.output_json:
        _write_json(args.output_json, all_items)
        print(f"\nInventory saved to {args.output_json}")


def cmd_download(client: SharePointClient, args: argparse.Namespace) -> None:
    """Download a file from SharePoint."""
    if not args.drive_id or not args.item_id:
        print(
            "Error: --drive-id and --item-id are required for the 'download' command.",
            file=sys.stderr,
        )
        sys.exit(1)
    content = client.download_file(drive_id=args.drive_id, item_id=args.item_id)
    output_path = Path(args.output) if args.output else Path(args.item_id + ".bin")
    output_path.write_bytes(content)
    print(f"Downloaded {len(content):,} bytes → {output_path}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_json(path: str, data: object) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, default=str)


# ---------------------------------------------------------------------------
# CLI definition
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="search_sharepoint",
        description="SharePoint site scanner and file search via Microsoft Graph API.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--config",
        default="SharePoint_Graph.json",
        metavar="PATH",
        help="Path to SharePoint_Graph.json config file (default: SharePoint_Graph.json)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # -- sites ---------------------------------------------------------------
    p_sites = sub.add_parser("sites", help="List SharePoint sites.")
    p_sites.add_argument(
        "--search",
        default="*",
        help="Site search query (default: '*' for all sites).",
    )

    # -- search --------------------------------------------------------------
    p_search = sub.add_parser("search", help="Search files by keyword.")
    p_search.add_argument("--site-id", dest="site_id", required=True,
                          help="SharePoint site ID.")
    p_search.add_argument("--keyword", default="FSRT",
                          help="Search keyword (default: FSRT).")
    p_search.add_argument("--max-results", dest="max_results", type=int, default=200,
                          help="Maximum number of results (default: 200).")
    p_search.add_argument("--output-json", dest="output_json", metavar="PATH",
                          help="Save results to a JSON file.")

    # -- inventory -----------------------------------------------------------
    p_inv = sub.add_parser("inventory", help="List all files in a site's libraries.")
    p_inv.add_argument("--site-id", dest="site_id", required=True,
                       help="SharePoint site ID.")
    p_inv.add_argument("--recursive", action="store_true",
                       help="Traverse sub-folders recursively.")
    p_inv.add_argument("--output-json", dest="output_json", metavar="PATH",
                       help="Save inventory to a JSON file.")

    # -- download ------------------------------------------------------------
    p_dl = sub.add_parser("download", help="Download a file from SharePoint.")
    p_dl.add_argument("--drive-id", dest="drive_id", required=True,
                      help="Document library drive ID.")
    p_dl.add_argument("--item-id", dest="item_id", required=True,
                      help="driveItem ID.")
    p_dl.add_argument("--output", metavar="PATH",
                      help="Local file path to save the download.")

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        client = SharePointClient.from_config(config_path=args.config)
    except FileNotFoundError:
        print(
            f"Error: Config file '{args.config}' not found. "
            "Copy SharePoint_Graph.json and fill in your tenant/client IDs.",
            file=sys.stderr,
        )
        sys.exit(1)
    except SharePointClientError as exc:
        print(f"Client configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    command_map = {
        "sites": cmd_sites,
        "search": cmd_search,
        "inventory": cmd_inventory,
        "download": cmd_download,
    }

    try:
        command_map[args.command](client, args)
    except SharePointClientError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
