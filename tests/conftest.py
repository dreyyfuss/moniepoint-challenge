import os

# Override DATABASE_URL before any src modules are imported, so that
# database.py creates a SQLite engine instead of requiring psycopg2.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
