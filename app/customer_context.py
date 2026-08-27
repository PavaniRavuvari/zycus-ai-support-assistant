from datetime import datetime, timedelta

class CustomerContext:
    """Provides customer/account context for support tickets."""

    def __init__(self, data_loader):
        self.data_loader = data_loader

    def get_account(self, account_id: str) -> dict | None:
        """Return account information for an account ID."""
        return self.data_loader.get_account(account_id)

    def get_ticket_history(self, account_id: str) -> list[dict]:
        """Return all tickets belonging to an account."""
        return self.data_loader.get_account_tickets(account_id)

    def get_recent_tickets(
        self,
        account_id: str,
        days: int = 90,
    ) -> list[dict]:
        """
        Return tickets from the last specified number of days.

        Uses the most recent ticket timestamp as the reference date
        so results remain deterministic.
        """

        tickets = self.get_ticket_history(account_id)

        if not tickets:
            return []

        ticket_dates = []

        for ticket in tickets:
            created_at = ticket.get("created_at")

            if not created_at:
                continue

            try:
                ticket_date = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                )
                ticket_dates.append(ticket_date)
            except ValueError:
                continue

        if not ticket_dates:
            return []

        reference_date = max(ticket_dates)
        cutoff_date = reference_date - timedelta(days=days)

        recent_tickets = []

        for ticket in tickets:
            created_at = ticket.get("created_at")

            if not created_at:
                continue

            try:
                ticket_date = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                )
            except ValueError:
                continue

            if ticket_date >= cutoff_date:
                recent_tickets.append(ticket)

        return recent_tickets

    def get_risk_signals(self, account: dict) -> list[str]:
        """Detect customer-risk signals from account information."""

        signals = []

        health_status = account.get("health_status", "")
        usage_trend = account.get("usage_trend", "")
        escalation_notes = account.get("escalation_notes", [])

        # Account health
        if health_status == "At Risk":
            signals.append("Customer health is At Risk")

        elif health_status == "Churning":
            signals.append("Customer is marked as Churning")

        # Usage trend
        if usage_trend == "Declining":
            signals.append("Customer usage is Declining")

        elif usage_trend == "Inactive":
            signals.append("Customer usage is Inactive")

        # Escalation notes
        risk_keywords = {
            "competitor": "Customer is considering a competing vendor",
            "competing vendor": "Customer is considering a competing vendor",
            "churn": "Escalation notes indicate churn risk",
            "cancel": "Escalation notes indicate possible cancellation",
            "cancellation": "Escalation notes indicate possible cancellation",
            "frustration": "Customer has expressed frustration",
            "response time": "Customer has concerns about response times",
            "champion left": "Customer champion has left the company",
        }

        for note in escalation_notes:
            note_lower = note.lower()

            for keyword, message in risk_keywords.items():
                if keyword in note_lower and message not in signals:
                    signals.append(message)

        return signals

    def build_context(self, account_id: str) -> dict | None:
        """Build customer context for the support pipeline."""

        account = self.get_account(account_id)

        if account is None:
            return None

        all_tickets = self.get_ticket_history(account_id)

        recent_tickets = self.get_recent_tickets(
            account_id,
            days=90,
        )

        # Count P1 tickets in last 90 days
        recent_p1_count = sum(
            1
            for ticket in recent_tickets
            if ticket.get("urgency") == "P1"
        )

        # Count currently open tickets
        open_statuses = {
            "Open",
            "In Progress",
            "Pending Customer",
        }

        open_ticket_count = sum(
            1
            for ticket in all_tickets
            if ticket.get("status") in open_statuses
        )

        risk_signals = self.get_risk_signals(account)

        return {
            "account": account,
            "ticket_history": all_tickets,
            "recent_tickets": recent_tickets,
            "open_ticket_count": open_ticket_count,
            "tickets_last_90d": len(recent_tickets),
            "p1_tickets_last_90d": recent_p1_count,
            "risk_signals": risk_signals,
        }