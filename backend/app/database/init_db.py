from pymongo import DESCENDING


def init_db(reports_collection) -> None:
    """Create required MongoDB indexes for saved reports."""
    reports_collection.create_index(
        [("created_at", DESCENDING), ("_id", DESCENDING)],
        name="idx_reports_created_at_id_desc",
    )
