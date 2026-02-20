from sqlalchemy.orm import Session
from sqlalchemy import func, text
from app.models.models import Account, Transaction, LedgerEntry, EntryType, TransactionStatus, AccountType
from app.schemas.schemas import TransferRequest, DepositRequest, WithdrawalRequest
from uuid import UUID
from decimal import Decimal
from fastapi import HTTPException
import uuid

class LedgerService:
    @staticmethod
    def get_balance(db: Session, account_id: UUID) -> Decimal:
        # Sum of Debits - Sum of Credits
        debits = db.query(func.sum(LedgerEntry.amount)).filter(
            LedgerEntry.account_id == account_id,
            LedgerEntry.entry_type == EntryType.DEBIT
        ).scalar() or Decimal(0)
        
        credits = db.query(func.sum(LedgerEntry.amount)).filter(
            LedgerEntry.account_id == account_id,
            LedgerEntry.entry_type == EntryType.CREDIT
        ).scalar() or Decimal(0)
        
        return debits - credits

    @staticmethod
    def create_account(db: Session, name: str, account_type: AccountType) -> Account:
        db_account = Account(name=name, account_type=account_type)
        db.add(db_account)
        db.commit()
        db.refresh(db_account)
        return db_account

    @staticmethod
    def record_transaction(db: Session, description: str, entries: list) -> Transaction:
        # 1. Validate Double Entry Principle (Sum of Debits == Sum of Credits)
        debit_sum = sum(e['amount'] for e in entries if e['entry_type'] == EntryType.DEBIT)
        credit_sum = sum(e['amount'] for e in entries if e['entry_type'] == EntryType.CREDIT)
        
        if debit_sum != credit_sum:
            raise HTTPException(status_code=400, detail="Double-entry mismatch: Debits must equal Credits")

        # 2. Start Transaction
        new_tx = Transaction(description=description, status=TransactionStatus.PENDING)
        db.add(new_tx)
        db.flush() # Get ID

        # 3. Process Entries with Balance Check
        for entry_data in entries:
            account_id = entry_data['account_id']
            amount = entry_data['amount']
            entry_type = entry_data['entry_type']

            # Row-level lock on the account to prevent concurrent modifications
            # We use READ COMMITTED + FOR UPDATE as requested
            account = db.query(Account).filter(Account.id == account_id).with_for_update().first()
            if not account:
                raise HTTPException(status_code=404, detail=f"Account {account_id} not found")

            # Check for negative balance if it's a CREDIT (outflow)
            # We skip this check for the SYSTEM_CASH_POD as it acts as the infinite source/sink of funds.
            if entry_type == EntryType.CREDIT and account.name != "SYSTEM_CASH_POD":
                current_balance = LedgerService.get_balance(db, account_id)
                if current_balance < amount:
                    new_tx.status = TransactionStatus.FAILED
                    db.commit()
                    raise HTTPException(status_code=400, detail=f"Insufficient funds in account {account_id}")

            ledger_entry = LedgerEntry(
                transaction_id=new_tx.id,
                account_id=account_id,
                amount=amount,
                entry_type=entry_type
            )
            db.add(ledger_entry)

        new_tx.status = TransactionStatus.COMPLETED
        db.commit()
        db.refresh(new_tx)
        return new_tx

    @staticmethod
    def deposit(db: Session, request: DepositRequest) -> Transaction:
        entries = [
            {'account_id': request.account_id, 'amount': request.amount, 'entry_type': EntryType.DEBIT}
        ]
        # In double-entry, a deposit usually comes FROM an internal "Cash" or "External" account.
        # But for this simple API, we might just model it as a single entry or balanced with a system account.
        # Requirement says: "verify that a successful transfer correctly generates one debit and one credit entry".
        # For deposits, let's assume a system-wide "CASH_VAULT" account exists or we create one.
        
        # Let's find/create a "System Deposit" account if not specified
        system_cash = db.query(Account).filter(Account.name == "SYSTEM_CASH_POD").first()
        if not system_cash:
            system_cash = Account(name="SYSTEM_CASH_POD", account_type=AccountType.CHECKING)
            db.add(system_cash)
            db.flush()
        
        entries = [
            {'account_id': request.account_id, 'amount': request.amount, 'entry_type': EntryType.DEBIT},
            {'account_id': system_cash.id, 'amount': request.amount, 'entry_type': EntryType.CREDIT}
        ]
        return LedgerService.record_transaction(db, request.description or "Deposit", entries)

    @staticmethod
    def withdraw(db: Session, request: WithdrawalRequest) -> Transaction:
        system_cash = db.query(Account).filter(Account.name == "SYSTEM_CASH_POD").first()
        if not system_cash:
            system_cash = Account(name="SYSTEM_CASH_POD", account_type=AccountType.CHECKING)
            db.add(system_cash)
            db.flush()

        entries = [
            {'account_id': request.account_id, 'amount': request.amount, 'entry_type': EntryType.CREDIT},
            {'account_id': system_cash.id, 'amount': request.amount, 'entry_type': EntryType.DEBIT}
        ]
        return LedgerService.record_transaction(db, request.description or "Withdrawal", entries)

    @staticmethod
    def transfer(db: Session, request: TransferRequest) -> Transaction:
        entries = [
            {'account_id': request.from_account_id, 'amount': request.amount, 'entry_type': EntryType.CREDIT},
            {'account_id': request.to_account_id, 'amount': request.amount, 'entry_type': EntryType.DEBIT}
        ]
        return LedgerService.record_transaction(db, request.description or "Transfer", entries)
