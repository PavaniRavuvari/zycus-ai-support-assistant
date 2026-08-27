import json
from pathlib import Path


ROOT = Path(__file__).parent

tickets_path = ROOT / "data" / "tickets.json"
accounts_path = ROOT / "data" / "accounts.json"


with open(tickets_path, "r", encoding="utf-8") as f:
    tickets = json.load(f)

with open(accounts_path, "r", encoding="utf-8") as f:
    accounts = json.load(f)


print("Dataset verification")
print("--------------------")
print(f"Tickets: {len(tickets)}")
print(f"Accounts: {len(accounts)}")

print("\nFirst ticket:")
print(tickets[0])

print("\nFirst account:")
print(accounts[0])

kb_files = list((ROOT / "knowledge-base").rglob("*.md"))

print(f"\nKnowledge-base documents: {len(kb_files)}")

for file in kb_files:
    print(f" - {file.relative_to(ROOT)}")