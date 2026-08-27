class AccountBrief:
    """Generates a deterministic customer account brief."""

    def __init__(self, customer_context):
        self.customer_context = customer_context

    def build_brief(self, account_id: str) -> dict | None:
        """
        Build a structured account brief using account information,
        recent ticket history, and customer risk signals.
        """

        context = self.customer_context.build_context(account_id)

        if context is None:
            return None

        account = context["account"]
        recent_tickets = context["recent_tickets"]
        risk_signals = context["risk_signals"]

        # --------------------------------------------------
        # Basic account information
        # --------------------------------------------------

        company = account.get("company", "Unknown customer")
        plan = account.get("plan_tier", "Unknown")
        arr = account.get("arr_usd", 0)
        health = account.get("health_status", "Unknown")
        usage = account.get("usage_trend", "Unknown")

        # --------------------------------------------------
        # Executive Summary
        # --------------------------------------------------

        executive_summary = (
            f"{company} is a {plan} customer with an ARR of ${arr:,}. "
            f"The current account health is {health}, with usage trend "
            f"reported as {usage}. "
        )

        if recent_tickets:
            executive_summary += (
                f"The customer has {len(recent_tickets)} ticket(s) "
                f"in the last 90 days. "
            )
        else:
            executive_summary += (
                "There are no tickets recorded in the last 90 days. "
            )

        if risk_signals:
            executive_summary += (
                "The account has identified customer-risk signals "
                "that should be considered during account engagement."
            )
        else:
            executive_summary += (
                "No significant customer-risk signals were identified."
            )

        # --------------------------------------------------
        # Open Risks / Flagged Issues
        # --------------------------------------------------

        open_risks = []

        # Add account-level risk signals.
        for signal in risk_signals:
            open_risks.append(signal)

        # Add important recent tickets.
        for ticket in recent_tickets:
            subject = ticket.get("subject", "")
            body = ticket.get("body", "")
            urgency = ticket.get("urgency", "")
            status = ticket.get("status", "")

            quote = body.strip() if body else subject

            # Flag P1 tickets.
            if urgency == "P1":
                open_risks.append(
                    {
                        "type": "P1 ticket",
                        "ticket_id": ticket.get("ticket_id"),
                        "status": status,
                        "quote": quote,
                    }
                )

            # Flag currently open tickets.
            elif status in {
                "Open",
                "In Progress",
                "Pending Customer",
            }:
                open_risks.append(
                    {
                        "type": "Open ticket",
                        "ticket_id": ticket.get("ticket_id"),
                        "status": status,
                        "quote": quote,
                    }
                )

        # --------------------------------------------------
        # Churn / Escalation Flags
        # --------------------------------------------------

        churn_escalation_flags = []

        # First check account-level escalation notes.
        escalation_notes = account.get(
            "escalation_notes",
            [],
        )

        for note in escalation_notes:
            churn_escalation_flags.append(
                {
                    "flag": "Escalation note",
                    "reason": note,
                }
            )

        # Keywords that indicate churn or escalation risk
        # in ticket subject/body.
        churn_keywords = {
            "churn": (
                "Ticket indicates possible churn risk."
            ),
            "cancel": (
                "Ticket indicates possible cancellation risk."
            ),
            "cancellation": (
                "Ticket indicates possible cancellation risk."
            ),
            "competitor": (
                "Ticket indicates the customer is considering a competitor."
            ),
            "competing vendor": (
                "Ticket indicates the customer is considering a "
                "competing vendor."
            ),
            "frustration": (
                "Ticket indicates customer frustration."
            ),
            "frustrated": (
                "Ticket indicates customer frustration."
            ),
            "response time": (
                "Ticket indicates concerns about support response time."
            ),
            "champion left": (
                "Ticket indicates that the customer champion has left."
            ),
        }

        # Check recent tickets for churn/escalation language.
        for ticket in recent_tickets:
            subject = ticket.get("subject", "")
            body = ticket.get("body", "")

            combined_text = f"{subject} {body}".lower()

            matched_keyword = None
            matched_reason = None

            for keyword, reason in churn_keywords.items():
                if keyword in combined_text:
                    matched_keyword = keyword
                    matched_reason = reason
                    break

            if matched_keyword:
                # Direct quote from the ticket.
                quote = body.strip() if body else subject

                churn_escalation_flags.append(
                    {
                        "flag": "Potential churn/escalation risk",
                        "reason": matched_reason,
                        "ticket_id": ticket.get("ticket_id"),
                        "quote": quote,
                    }
                )

        # --------------------------------------------------
        # TAM Talking Points
        # --------------------------------------------------

        tam_talking_points = []

        tam_talking_points.append(
            f"Customer: {company}"
        )

        tam_talking_points.append(
            f"Plan: {plan} | ARR: ${arr:,}"
        )

        tam_talking_points.append(
            f"Account health: {health}"
        )

        tam_talking_points.append(
            f"Usage trend: {usage}"
        )

        if context["tickets_last_90d"] > 0:
            tam_talking_points.append(
                f"Discuss the {context['tickets_last_90d']} "
                "ticket(s) recorded in the last 90 days."
            )

        if context["p1_tickets_last_90d"] > 0:
            tam_talking_points.append(
                f"Address the {context['p1_tickets_last_90d']} "
                "P1 ticket(s) from the last 90 days."
            )

        if risk_signals:
            tam_talking_points.append(
                "Review the identified customer-risk signals "
                "and agree on follow-up actions."
            )

        if usage in {"Declining", "Inactive"}:
            tam_talking_points.append(
                "Discuss product adoption and ways to improve "
                "customer usage."
            )

        if churn_escalation_flags:
            tam_talking_points.append(
                "Discuss the churn or escalation signals identified "
                "and agree on appropriate follow-up actions."
            )

        # --------------------------------------------------
        # Return structured account brief
        # --------------------------------------------------

        return {
            "account_id": account_id,
            "account": account,

            "executive_summary": executive_summary,

            "tickets_last_90d": context["tickets_last_90d"],
            "p1_tickets_last_90d": context["p1_tickets_last_90d"],
            "open_ticket_count": context["open_ticket_count"],

            "risk_signals": risk_signals,
            "open_risks": open_risks,
            "churn_escalation_flags": churn_escalation_flags,

            "tam_talking_points": tam_talking_points,
            "recent_tickets": recent_tickets,
        }