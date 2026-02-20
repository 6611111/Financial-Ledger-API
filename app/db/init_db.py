from app.db.session import engine
from sqlalchemy import text
import os

def apply_triggers():
    trigger_sql_path = "app/db/triggers.sql"
    if os.path.exists(trigger_sql_path):
        with open(trigger_sql_path, "r") as f:
            sql = f.read()
            with engine.connect() as conn:
                conn.execute(text(sql))
                conn.commit()

if __name__ == "__main__":
    apply_triggers()
