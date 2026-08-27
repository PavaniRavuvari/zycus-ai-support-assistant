class TicketTriage:
    """Combines ticket, customer, and knowledge-base information."""

    def __init__(self, data_loader, customer_context, knowledge_base):
        self.data_loader = data_loader
        self.customer_context = customer_context
        self.knowledge_base = knowledge_base

    def analyze_ticket(self, ticket: dict) -> dict:
        """
        Build a structured triage result for one support ticket.
        """

        account_id = ticket.get("account_id")

        # --------------------------------------------------
        # 1. Customer context
        # --------------------------------------------------

        customer = None

        if account_id:
            customer = self.customer_context.build_context(account_id)

        # --------------------------------------------------
        # 2. Basic ticket classification
        # --------------------------------------------------

        product = ticket.get("product", "Unknown")
        category = ticket.get("category", "Unknown")
        urgency = ticket.get("urgency", "P4")
        product_area = ticket.get("product_area", "Unknown")

        classification_reasoning = self._build_classification_reasoning(
            ticket
        )

        # --------------------------------------------------
        # 3. Knowledge-base retrieval
        # --------------------------------------------------

        query = f"{ticket.get('subject', '')} {ticket.get('body', '')}"

        kb_results = self.knowledge_base.search(
            query,
            top_k=3,
            product=product,
        )

        # --------------------------------------------------
        # 4. Known issue detection
        # --------------------------------------------------

        known_issue = None

        if kb_results:
            top_match = kb_results[0]

            # Treat a sufficiently relevant KB match
            # as a known issue/pattern.
            if top_match["score"] >= 20:
                known_issue = top_match

        # --------------------------------------------------
        # 5. Recommended responder team
        # --------------------------------------------------

        recommended_responder_team = self._recommend_responder_team(
            product=product,
            category=category,
            urgency=urgency,
        )

        # --------------------------------------------------
        # 6. Draft first response
        # --------------------------------------------------

        draft_first_response = self._draft_first_response(
            ticket=ticket,
            known_issue=known_issue,
            responder_team=recommended_responder_team,
        )

        # --------------------------------------------------
        # 7. Return structured triage result
        # --------------------------------------------------

        return {
            "ticket_id": ticket["ticket_id"],
            "subject": ticket.get("subject"),
            "product": product,
            "product_area": product_area,
            "category": category,
            "urgency": urgency,
            "classification_reasoning": classification_reasoning,
            "customer": customer,
            "risk_signals": (
                customer["risk_signals"]
                if customer
                else []
            ),
            "known_issue": known_issue,
            "kb_matches": kb_results,
            "recommended_responder_team": recommended_responder_team,
            "draft_first_response": draft_first_response,
        }

    def analyze_raw_ticket(
        self,
        subject: str,
        body: str,
    ) -> dict:
        """
        Analyze a raw support ticket containing only subject and body.

        This provides a simple callable interface for incoming tickets
        that are not yet present in the dataset.
        """

        text = f"{subject} {body}".lower()

        # ---------------------------------------
        # Infer product
        # ---------------------------------------

        product = "Unknown"

        product_keywords = {
            "DataBridge Pro": [
                "databridge",
                "data ingestion",
                "bulk archive",
            ],
            "AnalyticsHub": [
                "analyticshub",
                "analytics",
                "data source",
                "batch import",
            ],
            "CloudSync": [
                "cloudsync",
                "webhook",
                "snowflake",
                "sync",
            ],
            "SecureVault": [
                "securevault",
                "authentication",
                "sso",
                "access",
            ],
            "WorkflowEngine": [
                "workflowengine",
                "workflow",
            ],
        }

        for product_name, keywords in product_keywords.items():
            if any(keyword in text for keyword in keywords):
                product = product_name
                break

        # ---------------------------------------
        # Infer category
        # ---------------------------------------

        category = "How-To"

        if any(
            word in text
            for word in [
                "invoice",
                "billing",
                "payment",
                "charge",
                "subscription",
            ]
        ):
            category = "Billing"

        elif any(
            word in text
            for word in [
                "webhook",
                "integration",
                "sync",
                "snowflake",
                "api",
            ]
        ):
            category = "Integration"

        elif any(
            word in text
            for word in [
                "slow",
                "latency",
                "performance",
                "timeout",
            ]
        ):
            category = "Performance"

        elif any(
            word in text
            for word in [
                "lost",
                "deleted",
                "missing data",
                "data loss",
            ]
        ):
            category = "Data Loss"

        elif any(
            word in text
            for word in [
                "bug",
                "error",
                "failed",
                "failure",
                "crash",
                "not working",
            ]
        ):
            category = "Bug"

        # ---------------------------------------
        # Infer urgency
        # ---------------------------------------

        urgency = "P4"

        if any(
            word in text
            for word in [
                "production down",
                "complete outage",
                "all users",
                "data loss",
                "security breach",
            ]
        ):
            urgency = "P1"

        elif any(
            word in text
            for word in [
                "production",
                "blocked",
                "critical",
                "urgent",
            ]
        ):
            urgency = "P2"

        elif any(
            word in text
            for word in [
                "error",
                "failed",
                "not working",
                "unable",
                "issue",
            ]
        ):
            urgency = "P3"

        # ---------------------------------------
        # Build a ticket-like structure
        # ---------------------------------------

        ticket = {
            "ticket_id": "RAW-TICKET",
            "subject": subject,
            "body": body,
            "product": product,
            "category": category,
            "urgency": urgency,
        }

        return self.analyze_ticket(ticket)

    def _build_classification_reasoning(self, ticket: dict) -> str:
        """Create deterministic reasoning for the classification."""

        subject = ticket.get("subject", "")
        body = ticket.get("body", "")

        text = f"{subject} {body}".lower()

        category = ticket.get("category", "Unknown")
        urgency = ticket.get("urgency", "P4")
        product = ticket.get("product", "Unknown")

        reasons = []

        if any(
            word in text
            for word in [
                "error",
                "failed",
                "failure",
                "not working",
                "unable",
                "cannot",
                "can't",
                "issue",
            ]
        ):
            reasons.append(
                "The ticket describes a product or technical problem."
            )

        if any(
            word in text
            for word in [
                "integration",
                "webhook",
                "sync",
                "snowflake",
                "api",
                "import",
                "export",
            ]
        ):
            reasons.append(
                "The ticket contains integration or data-flow "
                "related terms."
            )

        if any(
            word in text
            for word in [
                "billing",
                "invoice",
                "charge",
                "payment",
                "plan",
            ]
        ):
            reasons.append(
                "The ticket contains billing or plan-related terms."
            )

        if any(
            word in text
            for word in [
                "login",
                "authentication",
                "sso",
                "password",
                "access",
                "permission",
                "403",
                "401",
            ]
        ):
            reasons.append(
                "The ticket contains authentication or "
                "access-related terms."
            )

        if not reasons:
            reasons.append(
                "Classification is based on the ticket's "
                "product and issue information."
            )

        return (
            f"Product: {product}. "
            f"Category: {category}. "
            f"Urgency: {urgency}. "
            + " ".join(reasons)
        )

    def _recommend_responder_team(
        self,
        product: str,
        category: str,
        urgency: str,
    ) -> str:
        """Recommend a deterministic support team."""

        category_lower = category.lower()
        product_lower = product.lower()

        if urgency == "P1":
            return "Technical Support - Critical Escalations"

        if category_lower == "billing":
            return "Billing & Account Support"

        if category_lower == "integration":
            return "Integration Support"

        if category_lower == "performance":
            return "Performance Engineering"

        if category_lower == "data loss":
            return "Data Reliability Engineering"

        if category_lower == "onboarding":
            return "Customer Onboarding"

        if category_lower == "how-to":
            return "Technical Support"

        if category_lower == "feature request":
            return "Product Management"

        if category_lower == "bug":
            return "Technical Support - Engineering Escalation"

        if product_lower:
            return f"{product} Technical Support"

        return "Technical Support"

    def _draft_first_response(
        self,
        ticket: dict,
        known_issue: dict | None,
        responder_team: str,
    ) -> str:
        """Create a deterministic first-response draft."""

        subject = ticket.get(
            "subject",
            "your support request",
        )

        if known_issue:
            issue_reference = (
                "We found a potentially relevant knowledge-base "
                f"article ('{known_issue['filename']}', "
                f"section: '{known_issue['section']}')."
            )
        else:
            issue_reference = (
                "We are reviewing the issue and the available "
                "troubleshooting information."
            )

        return (
            "Hi, thank you for contacting support regarding "
            f"'{subject}'. "
            f"We have reviewed your request and routed it to "
            f"{responder_team}. "
            f"{issue_reference} "
            "Our team will investigate the issue and follow up "
            "with the next steps."
        )