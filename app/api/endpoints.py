from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas import schemas
from app.services.ledger_service import LedgerService
from uuid import UUID
from typing import List

router = APIRouter()

@router.post("/accounts", response_model=schemas.Account)
def create_account(account: schemas.AccountCreate, db: Session = Depends(get_db)):
    return LedgerService.create_account(db, account.name, account.account_type)

@router.get("/accounts/{account_id}", response_model=schemas.Account)
def get_account(account_id: UUID, db: Session = Depends(get_db)):
    from app.models.models import Account
    db_account = db.query(Account).filter(Account.id == account_id).first()
    if not db_account:
        raise HTTPException(status_code=404, detail="Account not found")
    return db_account

@router.get("/accounts/{account_id}/ledger", response_model=schemas.BalanceResponse)
def get_ledger(account_id: UUID, db: Session = Depends(get_db)):
    balance = LedgerService.get_balance(db, account_id)
    from app.models.models import LedgerEntry
    entries = db.query(LedgerEntry).filter(LedgerEntry.account_id == account_id).all()
    return {
        "account_id": account_id,
        "balance": balance,
        "ledger_entries": entries
    }

@router.post("/transfers", response_model=schemas.Transaction)
def transfer(request: schemas.TransferRequest, db: Session = Depends(get_db)):
    return LedgerService.transfer(db, request)

@router.post("/deposits", response_model=schemas.Transaction)
def deposit(request: schemas.DepositRequest, db: Session = Depends(get_db)):
    return LedgerService.deposit(db, request)

@router.post("/withdrawals", response_model=schemas.Transaction)
def withdraw(request: schemas.WithdrawalRequest, db: Session = Depends(get_db)):
    return LedgerService.withdraw(db, request)
