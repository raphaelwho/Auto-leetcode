import argparse
import csv
import json
import sys
from pathlib import Path

import requests

CONFIG_FILE = Path("config.json")
SAVE_FILE = Path("save.csv")
API_BASE = "https://leetcode-stats-api.herokuapp.com/"


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with CONFIG_FILE.open() as f:
            return json.load(f)
    return {"users": ["raphael-lhs"]}


def fetch_stats(users: list) -> dict:
    stats = {}
    for user in users:
        try:
            response = requests.get(API_BASE + user, timeout=10)
            response.raise_for_status()
            data = response.json()
            stats[user] = data["totalSolved"]
        except requests.RequestException as e:
            print(f"Error fetching stats for {user}: {e}", file=sys.stderr)
        except KeyError:
            print(f"Unexpected response format for {user}", file=sys.stderr)
    return stats


def save_stats(stats: dict) -> None:
    with SAVE_FILE.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["username", "total_solved"])
        for user, count in stats.items():
            writer.writerow([user, count])
    print(f"Saved stats for {len(stats)} user(s) to {SAVE_FILE}")


def load_saved_stats() -> dict:
    if not SAVE_FILE.exists():
        print("No saved data found. Run 'save' first.", file=sys.stderr)
        sys.exit(1)
    stats = {}
    with SAVE_FILE.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            stats[row["username"]] = int(row["total_solved"])
    return stats


def cmd_save(_args) -> None:
    config = load_config()
    stats = fetch_stats(config["users"])
    if stats:
        save_stats(stats)


def cmd_check(_args) -> None:
    config = load_config()
    past = load_saved_stats()
    now = fetch_stats(config["users"])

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
