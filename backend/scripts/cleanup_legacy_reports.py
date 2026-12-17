"""One-off maintenance script to inspect or delete legacy unowned reports.

Defaults to dry-run mode. Requires --confirm-delete to delete documents.
Never deletes reports that have an owner_id.
"""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.database import (  # noqa: E402
    REPORTS_COLLECTION,
    create_mongo_client,
    get_mongo_db_name,
)

LEGACY_UNOWNED_FILTER = {
    "$or": [
        {"owner_id": {"$exists": False}},
        {"owner_id": None},
    ]
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect or delete legacy unowned reports in MongoDB."
    )
    parser.add_argument(
        "--confirm-delete",
        action="store_true",
        help="Actually delete matching legacy unowned reports (default is dry-run).",
    )
    args = parser.parse_args()

    load_dotenv(BACKEND_DIR / ".env")
    client = create_mongo_client()
    try:
        db = client[get_mongo_db_name()]
        reports = db[REPORTS_COLLECTION]
        count = reports.count_documents(LEGACY_UNOWNED_FILTER)
        print(f"Matching legacy unowned reports: {count}")

        if not args.confirm_delete:
            print("Dry-run mode: no documents deleted. Pass --confirm-delete to remove them.")
            return 0

        if count == 0:
            print("Nothing to delete.")
            return 0

        result = reports.delete_many(LEGACY_UNOWNED_FILTER)
        print(f"Deleted legacy unowned reports: {result.deleted_count}")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
