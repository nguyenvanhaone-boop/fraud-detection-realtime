"""Create a local account without putting passwords in arguments or logs."""
import argparse
import getpass
import os
import re

from .auth import AuthStore
from .database import Database


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("role", choices=["viewer", "analyst"])
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", args.username):
        parser.error("Username must contain 1-80 letters, digits, underscores or hyphens")
    password = getpass.getpass("Password (12-256 characters): ")
    if not 12 <= len(password) <= 256 or password != getpass.getpass("Confirm password: "):
        parser.error("Password length invalid or confirmation does not match")
    db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
                   "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
    AuthStore(db).create_user(args.username, password, args.role)
    print(f"Created {args.role} account {args.username}")


if __name__ == "__main__":
    main()
