import urllib.request
import json

alice_id = "e65f2b3f-f4ea-4a61-a986-f11fa87ec3f2"
url = f"http://localhost:8000/accounts/{alice_id}/ledger"

try:
    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())
        print(f"Account ID: {data['account_id']}")
        print(f"Current Balance: {data['balance']}")
        print("\nLedger History (Chronological):")
        print("-" * 80)
        
        # Sort by created_at just in case
        entries = sorted(data['ledger_entries'], key=lambda x: x['created_at'])
        
        for entry in entries:
            print(f"[{entry['created_at']}] {entry['entry_type']:<6} | {float(entry['amount']):>8.2f} | TX: {entry['transaction_id']}")
except Exception as e:
    print(f"Error: {e}")
