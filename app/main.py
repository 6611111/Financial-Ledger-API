from fastapi import FastAPI
from app.api.endpoints import router as api_router
from app.db.session import engine
from app.db.base_class import Base
from app.models.models import Account, Transaction, LedgerEntry # Import models to register them

# Note: In production, use Alembic for migrations. 
# For this task, we can use create_all for simplicity if not using Alembic.
Base.metadata.create_all(bind=engine)

# Apply triggers
from app.db.init_db import apply_triggers
try:
    apply_triggers()
except Exception as e:
    print(f"Error applying triggers: {e}")

app = FastAPI(title="Financial Ledger API", description="A double-entry bookkeeping API")

app.include_router(api_router)

@app.get("/")
def read_root():
    return {"message": "Financial Ledger API is running"}
