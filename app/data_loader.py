import json
from pathlib import Path


class DataLoader:
    """Loads and provides access to the Zycus mock dataset."""

    def __init__(self, data_dir: str | Path = "data"):
        self.data_dir = Path(data_dir)

        self.tickets_path = self.data_dir / "tickets.json"
        self.accounts_path = self.data_dir / "accounts.json"

        self.tickets = self._load_json(self.tickets_path)
        self.accounts = self._load_json(self.accounts_path)

        self.account_map = {
            account["account_id"]: account
            for account in self.accounts
        }

    @staticmethod
    def _load_json(path: Path):
        """Load a JSON file and return its contents."""
        if not path.exists():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def get_all_tickets(self) -> list[dict]:
        """Return all support tickets."""
        return self.tickets

    def get_all_accounts(self) -> list[dict]:
        """Return all customer accounts."""
        return self.accounts

    def get_ticket(self, ticket_id: str) -> dict | None:
        """Return a ticket by ticket ID."""
        for ticket in self.tickets:
            if ticket["ticket_id"] == ticket_id:
                return ticket

        return None

    def get_account(self, account_id: str) -> dict | None:
        """Return an account by account ID.

        Returns None when the account does not exist.
        """
        return self.account_map.get(account_id)

    def get_account_tickets(self, account_id: str) -> list[dict]:
        """Return all tickets belonging to an account."""
        return [
            ticket
            for ticket in self.tickets
            if ticket["account_id"] == account_id
        ]