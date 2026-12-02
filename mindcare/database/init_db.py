"""Create the database, tables and (optionally) the admin user.

Run from the project folder:   python -m database.init_db
"""
from app import create_app
from database.db import ensure_admin, init_schema


def main():
    app = create_app({"SKIP_MODEL_WARMUP": True})
    init_schema(app)
    print("Database and tables are ready (backend: %s)." % app.config["DB_BACKEND"])
    if ensure_admin(app):
        print("Admin account created for", app.config["ADMIN_EMAIL"])
    elif app.config["ADMIN_EMAIL"]:
        print("Admin account already exists.")
    else:
        print("No ADMIN_EMAIL / ADMIN_PASSWORD set, so no admin account was created.")


if __name__ == "__main__":
    main()
