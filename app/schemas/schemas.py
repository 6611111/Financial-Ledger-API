from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from app.models.models import AccountType, EntryType, TransactionStatus
from typing import List, Optional

# Account Schemas
class AccountBase(BaseModel):
    name: str
    account_type: AccountType

class AccountCreate(AccountBase):
    pass

class Account(AccountBase):
    id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# Ledger Entry Schemas
class LedgerEntryBase(BaseModel):
    account_id: UUID
    amount: Decimal
    entry_type: EntryType

class LedgerEntry(LedgerEntryBase):
    id: UUID
    transaction_id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# Transaction Schemas
class TransactionBase(BaseModel):
    description: Optional[str] = None

class TransactionCreate(TransactionBase):
    entries: List[LedgerEntryBase]

class Transaction(TransactionBase):
    id: UUID
    status: TransactionStatus
    created_at: datetime
    entries: List[LedgerEntry]
    model_config = ConfigDict(from_attributes=True)

# Operation Schemas
class TransferRequest(BaseModel):
    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal
    description: Optional[str] = None

class DepositRequest(BaseModel):
    account_id: UUID
    amount: Decimal
    description: Optional[str] = None

class WithdrawalRequest(BaseModel):
    account_id: UUID
    amount: Decimal
    description: Optional[str] = None

class BalanceResponse(BaseModel):
    account_id: UUID
    balance: Decimal
    ledger_entries: List[LedgerEntry]
