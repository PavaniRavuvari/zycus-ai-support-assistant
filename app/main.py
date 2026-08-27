from app.customer_context import CustomerContext
from app.data_loader import DataLoader
from app.kb_retriever import KnowledgeBase
from app.triage import TicketTriage
from app.account_brief import AccountBrief


def main():
    # --------------------------------------------------
    # Initialize application components
    # --------------------------------------------------

    loader = DataLoader()
    customer_context = CustomerContext(loader)
    kb = KnowledgeBase()

    triage = TicketTriage(
        data_loader=loader,
        customer_context=customer_context,
        knowledge_base=kb,
    )

    account_brief = AccountBrief(customer_context)

    # --------------------------------------------------
    # Application information
    # --------------------------------------------------

    print("Zycus AI Support Assistant")
    print("===========================")

    print(f"Tickets loaded: {len(loader.get_all_tickets())}")
    print(f"Accounts loaded: {len(loader.get_all_accounts())}")
    print(f"KB chunks loaded: {len(kb.get_chunks())}")

    # --------------------------------------------------
    # TRIAGE ENGINE TEST
    # --------------------------------------------------

    test_ticket = None

    for ticket in loader.get_all_tickets():
        if loader.get_account(ticket["account_id"]) is not None:
            test_ticket = ticket
            break

    if test_ticket is None:
        print("ERROR: No ticket with a valid account found.")
        return

    triage_result = triage.analyze_ticket(test_ticket)

    print("\n\nTRIAGE ENGINE TEST")
    print("==================")

    print(f"Ticket ID: {triage_result['ticket_id']}")
    print(f"Product: {triage_result['product']}")
    print(f"Category: {triage_result['category']}")
    print(f"Urgency: {triage_result['urgency']}")

    # Customer information
    if triage_result["customer"]:
        account = triage_result["customer"]["account"]

        print("\nCustomer:")
        print(f"  Company: {account['company']}")
        print(f"  ARR: {account['arr_usd']}")
        print(f"  Health: {account['health_status']}")
        print(
            f"  Open tickets: "
            f"{triage_result['customer']['open_ticket_count']}"
        )
    else:
        print("\nCustomer: Account information unavailable")

    # Risk signals
    print("\nRisk Signals:")

    if triage_result["risk_signals"]:
        for signal in triage_result["risk_signals"]:
            print(f"  - {signal}")
    else:
        print("  No significant risk signals detected.")

    # Classification reasoning
    print("\nClassification Reasoning:")
    print(f"  {triage_result['classification_reasoning']}")

    # Known issue
    print("\nKnown Issue:")

    if triage_result["known_issue"]:
        issue = triage_result["known_issue"]

        print(f"  Matched: {issue['filename']}")
        print(f"  Section: {issue['section']}")
        print(f"  Score: {issue['score']}")
    else:
        print("  No known issue match found.")

    # Recommended team
    print("\nRecommended Responder Team:")
    print(f"  {triage_result['recommended_responder_team']}")

    # Draft response
    print("\nDraft First Response:")
    print(f"  {triage_result['draft_first_response']}")

    # KB matches
    for rank, result in enumerate(
        triage_result["kb_matches"],
        start=1,
    ):
        print(
            f"  {rank}. "
            f"{result['filename']} | "
            f"{result['section']} | "
            f"score={result['score']}"
        )

    # --------------------------------------------------
    # REAL TICKET / KB RETRIEVAL TESTS
    # --------------------------------------------------

    print("\n\nREAL TICKET RETRIEVAL TESTS")
    print("===========================")

    test_tickets = loader.get_all_tickets()[:5]

    for ticket in test_tickets:
        query = f"{ticket['subject']} {ticket['body']}"

        results = kb.search(
            query,
            top_k=3,
            product=ticket["product"],
        )

        print("\n" + "-" * 60)
        print(f"Ticket ID: {ticket['ticket_id']}")
        print(f"Subject: {ticket['subject']}")
        print(f"Product: {ticket['product']}")
        print(f"Category: {ticket['category']}")
        print(f"Urgency: {ticket['urgency']}")

        print("\nTop KB matches:")

        if not results:
            print("  No KB match found.")
            continue

        for rank, result in enumerate(results, start=1):
            print(
                f"  {rank}. "
                f"{result['filename']} | "
                f"{result['section']} | "
                f"score={result['score']}"
            )

    # --------------------------------------------------
    # CUSTOMER CONTEXT TESTS
    # --------------------------------------------------

    print("\n\nCUSTOMER CONTEXT TESTS")
    print("======================")

    first_account = loader.get_all_accounts()[0]
    valid_account_id = first_account["account_id"]

    context = customer_context.build_context(valid_account_id)

    print("\nValid account test:")
    print(f"Account ID: {valid_account_id}")

    if context is None:
        print("ERROR: Valid account was not found.")
    else:
        account = context["account"]

        print(f"Company: {account['company']}")
        print(f"Plan: {account['plan_tier']}")
        print(f"ARR: {account['arr_usd']}")
        print(f"Health: {account['health_status']}")
        print(f"Tickets found: {context['open_ticket_count']}")

    # Missing account test
    missing_account_id = "ACC-DOES-NOT-EXIST"

    missing_context = customer_context.build_context(
        missing_account_id
    )

    print("\nMissing account test:")
    print(f"Account ID: {missing_account_id}")

    if missing_context is None:
        print("Correctly handled missing account.")
    else:
        print("ERROR: Missing account should return None.")

    # --------------------------------------------------
    # CUSTOMER RISK ANALYSIS TEST
    # --------------------------------------------------

    print("\n\nCUSTOMER RISK ANALYSIS TEST")
    print("===========================")

    risk_account_id = first_account["account_id"]

    risk_context = customer_context.build_context(
        risk_account_id
    )

    if risk_context is None:
        print("Account not found.")
    else:
        print(f"Account ID: {risk_account_id}")
        print(
            f"Company: "
            f"{risk_context['account']['company']}"
        )

        print(
            f"Tickets last 90d: "
            f"{risk_context['tickets_last_90d']}"
        )

        print(
            f"P1 tickets last 90d: "
            f"{risk_context['p1_tickets_last_90d']}"
        )

        print("\nRisk signals:")

        if risk_context["risk_signals"]:
            for signal in risk_context["risk_signals"]:
                print(f"  - {signal}")
        else:
            print("  No significant risk signals detected.")

    # --------------------------------------------------
    # RAW TICKET INPUT TEST
    # --------------------------------------------------

    print("\n\nRAW TICKET INPUT TEST")
    print("=====================")

    raw_result = triage.analyze_raw_ticket(
        subject="CloudSync webhook is failing",
        body=(
            "Our webhook from CloudSync is not reaching "
            "Snowflake and the integration is blocked."
        ),
    )

    print(f"Product: {raw_result['product']}")
    print(f"Category: {raw_result['category']}")
    print(f"Urgency: {raw_result['urgency']}")

    print("\nClassification Reasoning:")
    print(f"  {raw_result['classification_reasoning']}")

    print("\nKnown Issue:")

    if raw_result["known_issue"]:
        issue = raw_result["known_issue"]

        print(
            f"  {issue['filename']} | "
            f"{issue['section']}"
        )
    else:
        print("  No known issue match found.")

    print("\nRecommended Responder Team:")
    print(f"  {raw_result['recommended_responder_team']}")

    print("\nDraft First Response:")
    print(f"  {raw_result['draft_first_response']}")

    # --------------------------------------------------
    # TASK 2 - ACCOUNT BRIEF TEST
    # --------------------------------------------------

    print("\n\nACCOUNT BRIEF TEST")
    print("==================")

    # Use the first account from the dataset.
    brief_account_id = first_account["account_id"]

    brief = account_brief.build_brief(
        brief_account_id
    )

    if brief is None:
        print("ERROR: Account brief could not be generated.")
    else:
        account = brief["account"]

        print(f"Account ID: {brief['account_id']}")
        print(f"Company: {account['company']}")
        print(f"Plan: {account['plan_tier']}")
        print(f"ARR: {account['arr_usd']}")
        print(f"Health: {account['health_status']}")
        print(f"Usage Trend: {account['usage_trend']}")

        print(
            f"Tickets last 90d: "
            f"{brief['tickets_last_90d']}"
        )

        print(
            f"P1 tickets last 90d: "
            f"{brief['p1_tickets_last_90d']}"
        )

        # --------------------------------------------------
        # Section 1 - Executive Summary
        # --------------------------------------------------

        print("\nExecutive Summary:")
        print(f"  {brief['executive_summary']}")

        # --------------------------------------------------
        # Section 2 - Open Risks & Flagged Issues
        # --------------------------------------------------

        print("\nOpen Risks & Flagged Issues:")

        if brief["open_risks"]:
            for risk in brief["open_risks"]:

                # Account-level risk signal
                if isinstance(risk, str):
                    print(f"  - {risk}")

                # Ticket-level risk
                elif isinstance(risk, dict):
                    print(
                        f"  - {risk['type']} | "
                        f"Ticket: {risk['ticket_id']} | "
                        f"Status: {risk['status']}"
                    )

                    print(
                        f"    Direct Quote: "
                        f"\"{risk['quote']}\""
                    )
        else:
            print("  No open risks or flagged issues.")

        # --------------------------------------------------
        # Churn / Escalation Flags
        # --------------------------------------------------

        print("\nChurn / Escalation Flags:")

        if brief["churn_escalation_flags"]:

            for flag in brief["churn_escalation_flags"]:

                print(f"  - Flag: {flag['flag']}")
                print(f"    Reason: {flag['reason']}")

                if "ticket_id" in flag:
                    print(
                        f"    Ticket ID: "
                        f"{flag['ticket_id']}"
                    )

                if "quote" in flag:
                    print(
                        f"    Direct Quote: "
                        f"\"{flag['quote']}\""
                    )

        else:
            print(
                "  No churn or escalation flags "
                "identified."
            )

        # --------------------------------------------------
        # Section 3 - TAM Talking Points
        # --------------------------------------------------

        print("\nRecommended TAM Talking Points:")

        if brief["tam_talking_points"]:
            for point in brief["tam_talking_points"]:
                print(f"  - {point}")
        else:
            print("  No specific talking points generated.")


    # --------------------------------------------------
    # FINAL TASK 2 TICKET CHURN VALIDATION
    # --------------------------------------------------

    print("\n\nFINAL TASK 2 TICKET CHURN VALIDATION")
    print("===================================")

    keywords = [
        "churn",
        "cancel",
        "cancellation",
        "competitor",
        "competing vendor",
        "escalation",
        "frustrated",
        "frustration",
        "response time",
        "champion left",
    ]

    matches = []

    for ticket in loader.get_all_tickets():

        text = (
            f"{ticket.get('subject', '')} "
            f"{ticket.get('body', '')}"
        ).lower()

        matched = []

        for keyword in keywords:
            if keyword in text:
                matched.append(keyword)

        if matched:
            matches.append((ticket, matched))


    if matches:

        print(f"Found {len(matches)} ticket(s) with churn/escalation language.")

        for ticket, matched_keywords in matches:

            print("\n-----------------------------------")
            print(f"Ticket ID: {ticket.get('ticket_id')}")
            print(f"Account ID: {ticket.get('account_id')}")
            print(f"Subject: {ticket.get('subject')}")
            print(f"Matched keywords: {matched_keywords}")

            print("Direct Quote:")
            print(f"\"{ticket.get('body', '')}\"")

    else:

        print("No ticket-level churn/escalation language found.")
        print("Account-level escalation notes are present and are handled separately.")

    

    
if __name__ == "__main__":
    main()