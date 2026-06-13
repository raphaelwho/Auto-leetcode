import argparse
import csv
import json
import sys
import urllib.parse
from pathlib import Path

import requests

CONFIG_FILE = Path("config.json")
SAVE_FILE = Path("save.csv")
API_BASE = "https://leetcode-stats-api.herokuapp.com/"


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open() as f:
                config = json.load(f)
        except json.JSONDecodeError as e:
            print(f"Invalid config.json: {e}", file=sys.stderr)
            sys.exit(1)
        users = config.get("users")
        if not users:
            print("config.json is missing the 'users' key.", file=sys.stderr)
            sys.exit(1)
        return config
    return {"users": ["raphael-lhs"]}


def fetch_stats(users: list) -> dict:
    stats = {}
    for user in users:
        try:
            encoded = urllib.parse.quote(user, safe="")
            response = requests.get(API_BASE + encoded, timeout=10)
            response.raise_for_status()
            data = response.json()
            stats[user] = data["totalSolved"]
        except requests.RequestException as e:
            print(f"Error fetching stats for {user}: {e}", file=sys.stderr)
        except KeyError:
            print(f"Unexpected response format for {user}", file=sys.stderr)
    return stats


def save_stats(stats: dict) -> None:
    tmp = SAVE_FILE.with_suffix(".tmp")
    try:
        with tmp.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["username", "total_solved"])
            writer.writerows(stats.items())
        tmp.rename(SAVE_FILE)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    print(f"Saved stats for {len(stats)} user(s) to {SAVE_FILE}")


def load_saved_stats() -> dict:
    if not SAVE_FILE.exists():
        print("No saved data found. Run 'save' first.", file=sys.stderr)
        sys.exit(1)
    stats = {}
    with SAVE_FILE.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                stats[row["username"]] = int(row["total_solved"])
            except (ValueError, KeyError) as e:
                print(f"Corrupted row in {SAVE_FILE}: {e}", file=sys.stderr)
                sys.exit(1)
    return stats


def cmd_save(_args) -> None:
    config = load_config()
    users = config["users"]
    stats = fetch_stats(users)
    failed = [u for u in users if u not in stats]
    if failed:
        print(
            f"Aborting save: failed to fetch {len(failed)} user(s): {', '.join(failed)}",
            file=sys.stderr,
        )
        sys.exit(1)
    save_stats(stats)


def cmd_check(_args) -> None:
    config = load_config()
    users = config["users"]
    past = load_saved_stats()
    now = fetch_stats(users)

    if not now:
        print("Error: could not fetch stats for any user.", file=sys.stderr)
        sys.exit(1)

    missing = [u for u in users if u not in now]
    if missing:
        print(
            f"Warning: skipped {len(missing)} user(s) due to fetch errors: {', '.join(missing)}",
            file=sys.stderr,
        )

    no_progress = []
    for user, current in now.items():
        saved = past.get(user, 0)
        if current <= saved:
            no_progress.append(user)
            print(f"{user}: no progress (was {saved}, now {current})")
        else:
            print(f"{user}: +{current - saved} problems (was {saved}, now {current})")

    if no_progress:
        print(f"\n{len(no_progress)} user(s) made no progress: {', '.join(no_progress)}")


def main():
    parser = argparse.ArgumentParser(description="Track LeetCode progress for users")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("save", help="Fetch and save current stats as baseline")
    subparsers.add_parser("check", help="Check progress against saved baseline")
    args = parser.parse_args()

    if args.command == "save":
        cmd_save(args)
    elif args.command == "check":
        cmd_check(args)


if __name__ == "__main__":
    main()
