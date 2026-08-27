import re


class AccountHealthSummarizer:
    """Builds a deterministic TAM account health brief."""

    def __init__(self, customer_context):
        self.customer_context = customer_context

    def _find_risk_evidence(self, tickets: list[dict]) -> list[dict]:
        """
        Find ticket text that contains potential churn or escalation signals.
        """

        risk_keywords = [
            "competitor",
            "competing vendor",
            "cancel",
            "cancellation",
            "churn",
            "leaving",
            "switch",
            "frustrated",
            "frustration",
            "unhappy",
            "urgent",
            "escalate",
            "escalation",
            "business impact",
            "critical",
        ]

        evidence = []

        for ticket in tickets:
            text = ticket.get("body", "").strip()

            if not text:
                continue

            sentences = re.split(r"(?<=[.!?])\s+", text)

            for sentence in sentences:
                sentence_clean = sentence.strip()

                if not sentence_clean:
                    continue

                sentence_lower = sentence_clean.lower()

                matched_keyword = None

                for keyword in risk_keywords:
                    if keyword in sentence_lower:
                        matched_keyword = keyword
                        break

                if matched_keyword:
                    evidence.append(
                        {
                            "ticket_id": ticket.get("ticket_id"),
                            "subject": ticket.get("subject"),
                            "quote": sentence_clean,
                            "keyword": matched_keyword,
                        }
                    )

        return evidence

    def _build_executive_summary(
        self,
        account: dict,
        recent_tickets: list[dict],
        risk_signals: list[str],
    ) -> str:
        """Build a deterministic 3–5 sentence executive summary."""

        company = account.get("company", "Unknown customer")
        health = account.get("health_status", "Unknown")
        usage = account.get("usage_trend", "Unknown")
        plan = account.get("plan_tier", "Unknown")
        arr = account.get("arr_usd", 0)

        summary = (
            f"{company} is currently classified as {health} with "
            f"{usage} usage on the {plan} plan. "
            f"The account has {len(recent_tickets)} ticket(s) in the "
            f"last 90 days and an ARR of ${arr:,}. "
        )

        if risk_signals:
            summary += (
                f"There are {len(risk_signals)} identified customer-risk "
                f"signal(s) that should be reviewed by the TAM. "
            )
        else:
            summary += (
                "No significant account-level risk signals were detected. "
            )

        summary += (
            "The recent ticket history should be reviewed alongside "
            "these account-level signals during the next customer discussion."
        )

        return summary

    def _build_risks(
        self,
        account: dict,
        context: dict,
        ticket_evidence: list[dict],
    ) -> list[dict]:
        """Combine account-level and ticket-level risk signals."""

        risks = []

        # Account-level signals
        for signal in context["risk_signals"]:
            risks.append(
                {
                    "type": "Account signal",
                    "description": signal,
                    "evidence": None,
                }
            )

        # Ticket-level signals
        for evidence in ticket_evidence:
            risks.append(
                {
                    "type": "Ticket signal",
                    "description": (
                        f"{evidence['ticket_id']}: "
                        f"{evidence['subject']}"
                    ),
                    "evidence": evidence["quote"],
                }
            )

        return risks

    def _build_talking_points(
        self,
        account: dict,
        context: dict,
        risks: list[dict],
    ) -> list[str]:
        """Create deterministic talking points for the TAM."""

        talking_points = []

        health = account.get("health_status")
        usage = account.get("usage_trend")

        if health in {"At Risk", "Churning"}:
            talking_points.append(
                "Discuss the main factors contributing to the current "
                f"{health.lower()} account health."
            )

        if usage in {"Declining", "Inactive"}:
            talking_points.append(
                f"Discuss the customer's {usage.lower()} usage trend "
                "and identify adoption blockers."
            )

        if context["tickets_last_90d"] > 0:
            talking_points.append(
                "Review recent support tickets and confirm whether the "
                "underlying issues have been fully resolved."
            )

        for signal in context["risk_signals"]:
            signal_lower = signal.lower()

            if "competing vendor" in signal_lower:
                talking_points.append(
                    "Ask about the competing vendor evaluation and "
                    "understand the customer's decision criteria."
                )

            elif "churn" in signal_lower:
                talking_points.append(
                    "Discuss retention concerns and identify actions "
                    "that could reduce churn risk."
                )

            elif "frustration" in signal_lower:
                talking_points.append(
                    "Discuss recent customer frustrations and agree "
                    "on concrete improvements."
                )

            elif "response time" in signal_lower:
                talking_points.append(
                    "Review support response times and agree on "
                    "expectations for future escalations."
                )

            elif "champion" in signal_lower:
                talking_points.append(
                    "Identify the customer's current internal champion "
                    "and confirm the stakeholder map."
                )

        if not talking_points:
            talking_points.append(
                "Review overall account health, product adoption, "
                "and upcoming customer priorities."
            )

        return talking_points

    def build_brief(self, account_id: str) -> dict | None:
        """
        Build the complete three-section TAM account health brief.
        """

        context = self.customer_context.build_context(account_id)

        if context is None:
            return None

        account = context["account"]
        recent_tickets = context["recent_tickets"]

        ticket_evidence = self._find_risk_evidence(
            recent_tickets
        )

        risks = self._build_risks(
            account=account,
            context=context,
            ticket_evidence=ticket_evidence,
        )

        talking_points = self._build_talking_points(
            account=account,
            context=context,
            risks=risks,
        )

        executive_summary = self._build_executive_summary(
            account=account,
            recent_tickets=recent_tickets,
            risk_signals=context["risk_signals"],
        )

        return {
            "account_id": account_id,
            "company": account["company"],
            "executive_summary": executive_summary,
            "open_risks": risks,
            "talking_points": talking_points,
        }