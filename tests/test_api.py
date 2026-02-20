import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import get_db
from app.db.base_class import Base
from app.models.models import AccountType, EntryType
import uuid

# Setup test database (SQLite for fast tests, but triggers won't work perfectly)
# For full trigger verification, we'd need a real Postgres test container
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def test_create_account():
    response = client.post("/accounts", json={"name": "Test Account", "account_type": "CHECKING"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Account"
    assert data["account_type"] == "CHECKING"
    return data["id"]

def test_deposit():
    acc_id = test_create_account()
    response = client.post("/deposits", json={"account_id": acc_id, "amount": 100.0, "description": "Gift"})
    assert response.status_code == 200
    tx = response.json()
    assert tx["status"] == "COMPLETED"
    
    # Verify balance
    resp = client.get(f"/accounts/{acc_id}/ledger")
    assert resp.json()["balance"] == 100.0

def test_transfer_insufficient_funds():
    acc1 = test_create_account()
    acc2 = test_create_account()
    
    response = client.post("/transfers", json={
        "from_account_id": acc1,
        "to_account_id": acc2,
        "amount": 50.0
    })
    assert response.status_code == 400
    assert "Insufficient funds" in response.json()["detail"]

def test_successful_transfer():
    acc1 = test_create_account()
    acc2 = test_create_account()
    
    # Deposit into acc1
    client.post("/deposits", json={"account_id": acc1, "amount": 200.0})
    
    # Transfer
    response = client.post("/transfers", json={
        "from_account_id": acc1,
        "to_account_id": acc2,
        "amount": 150.0
    })
    assert response.status_code == 200
    
    # Check balances
    assert client.get(f"/accounts/{acc1}/ledger").json()["balance"] == 50.0
    assert client.get(f"/accounts/{acc2}/ledger").json()["balance"] == 150.0
