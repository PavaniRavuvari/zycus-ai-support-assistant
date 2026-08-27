import json
import re
from pathlib import Path

from app.data_loader import DataLoader
from app.customer_context import CustomerContext
from app.kb_retriever import KnowledgeBase
from app.triage import TicketTriage
from app.account_brief import AccountBrief


# ============================================================
# Helper functions
# ============================================================

def sentence_count(text):
    """Count sentences approximately for deterministic validation."""
    if not text:
        return 0

    sentences = re.split(r"[.!?]+", text)
    return len([s for s in sentences if s.strip()])


def normalize(value):
    """Create deterministic JSON-safe representation."""
    return json.dumps(
        value,
        sort_keys=True,
        default=str,
    )


def get_account_brief(account_brief, account_id):
    """
    Support the current build_brief() implementation.
    """
    return account_brief.build_brief(account_id)


def score_checks(checks):
    """
    Score a test case.

    Quality score:
        passed checks / total checks

    Pass:
        all checks pass.
    """
    if not checks:
        return False, 0.0

    passed = sum(1 for check in checks if check["passed"])
    total = len(checks)

    score = passed / total
    passed_all = passed == total

    return passed_all, round(score, 2)


# ============================================================
# Task 1 Evaluation
# ============================================================

def run_task1_evaluation(loader, triage):
    """
    Evaluate Task 1: Intelligent Ticket Triage Agent.

    5 test cases:
      1. DataBridge Pro ticket
      2. AnalyticsHub ticket
      3. CloudSync ticket
      4. SecureVault ticket
      5. Adversarial raw ticket with missing metadata
    """

    test_cases = [
        {
            "name": "T1-01 DataBridge billing ticket",
            "type": "dataset",
            "ticket_id": "TKT-10000",
            "expected": {
                "product": "DataBridge Pro",
                "category": "Billing",
                "urgency": "P2",
            },
        },
        {
            "name": "T1-02 AnalyticsHub integration ticket",
            "type": "dataset",
            "ticket_id": "TKT-10001",
            "expected": {
                "product": "AnalyticsHub",
                "category": "Integration",
                "urgency": "P3",
            },
        },
        {
            "name": "T1-03 CloudSync ticket",
            "type": "dataset",
            "ticket_id": "TKT-10002",
            "expected": {
                "product": "CloudSync",
                "category": "Billing",
                "urgency": "P2",
            },
        },
        {
            "name": "T1-04 SecureVault ticket",
            "type": "dataset",
            "ticket_id": "TKT-10003",
            "expected": {
                "product": "SecureVault",
                "category": "How-To",
                "urgency": "P3",
            },
        },
        {
            "name": "T1-05 Adversarial raw ticket with missing metadata",
            "type": "raw",
            "subject": "CloudSync webhook is failing",
            "body": (
                "The webhook is not reaching Snowflake. "
                "No impact details were provided."
            ),
            "expected": {
                "product": "CloudSync",
                "category": "Integration",
                "urgency": "P4",
            },
        },
    ]

    results = []

    print("\n\nTASK 1 EVALUATION")
    print("=================")

    for case in test_cases:

        checks = []

        try:

            # ------------------------------------------------
            # Run system
            # ------------------------------------------------

            if case["type"] == "dataset":

                ticket = next(
                    (
                        t
                        for t in loader.get_all_tickets()
                        if t.get("ticket_id") == case["ticket_id"]
                    ),
                    None,
                )

                if ticket is None:
                    raise ValueError(
                        f"Ticket {case['ticket_id']} not found."
                    )

                output = triage.analyze_ticket(ticket)

            else:

                output = triage.analyze_raw_ticket(
                    subject=case["subject"],
                    body=case["body"],
                )

            expected = case["expected"]

            # ------------------------------------------------
            # Check 1: Product
            # ------------------------------------------------

            checks.append(
                {
                    "name": "product classification",
                    "passed": (
                        output.get("product")
                        == expected["product"]
                    ),
                    "expected": expected["product"],
                    "actual": output.get("product"),
                }
            )

            # ------------------------------------------------
            # Check 2: Category
            # ------------------------------------------------

            checks.append(
                {
                    "name": "category classification",
                    "passed": (
                        output.get("category")
                        == expected["category"]
                    ),
                    "expected": expected["category"],
                    "actual": output.get("category"),
                }
            )

            # ------------------------------------------------
            # Check 3: Urgency
            # ------------------------------------------------

            checks.append(
                {
                    "name": "urgency classification",
                    "passed": (
                        output.get("urgency")
                        == expected["urgency"]
                    ),
                    "expected": expected["urgency"],
                    "actual": output.get("urgency"),
                }
            )

            # ------------------------------------------------
            # Check 4: Classification reasoning
            # ------------------------------------------------

            reasoning = output.get(
                "classification_reasoning",
                "",
            )

            checks.append(
                {
                    "name": "classification reasoning exists",
                    "passed": bool(reasoning.strip()),
                    "expected": "non-empty reasoning",
                    "actual": reasoning[:100],
                }
            )

            # ------------------------------------------------
            # Check 5: Known issue field
            # ------------------------------------------------

            checks.append(
                {
                    "name": "known issue detection field",
                    "passed": "known_issue" in output,
                    "expected": "known_issue field present",
                    "actual": (
                        "present"
                        if "known_issue" in output
                        else "missing"
                    ),
                }
            )

            # ------------------------------------------------
            # Check 6: Responder team
            # ------------------------------------------------

            responder = output.get(
                "recommended_responder_team",
                "",
            )

            checks.append(
                {
                    "name": "recommended responder team",
                    "passed": bool(responder),
                    "expected": "non-empty team",
                    "actual": responder,
                }
            )

            # ------------------------------------------------
            # Check 7: Draft response
            # ------------------------------------------------

            draft = output.get(
                "draft_first_response",
                "",
            )

            checks.append(
                {
                    "name": "draft first response",
                    "passed": bool(draft.strip()),
                    "expected": "non-empty response",
                    "actual": draft[:100],
                }
            )

            # ------------------------------------------------
            # Check 8: Determinism
            # ------------------------------------------------

            if case["type"] == "dataset":
                second_output = triage.analyze_ticket(ticket)
            else:
                second_output = triage.analyze_raw_ticket(
                    subject=case["subject"],
                    body=case["body"],
                )

            deterministic = (
                normalize(output)
                == normalize(second_output)
            )

            checks.append(
                {
                    "name": "deterministic output",
                    "passed": deterministic,
                    "expected": "same output on repeated run",
                    "actual": (
                        "identical"
                        if deterministic
                        else "different"
                    ),
                }
            )

        except Exception as exc:

            checks.append(
                {
                    "name": "execution",
                    "passed": False,
                    "expected": "no exception",
                    "actual": str(exc),
                }
            )

        passed, quality_score = score_checks(checks)

        result = {
            "test_id": case["name"],
            "passed": passed,
            "quality_score": quality_score,
            "checks": checks,
        }

        results.append(result)

        print(
            f"{case['name']}: "
            f"{'PASS' if passed else 'FAIL'} "
            f"(score={quality_score:.2f})"
        )

    return results


# ============================================================
# Task 2 Evaluation
# ============================================================

class IncompleteCustomerContext:
    """
    Adversarial test context.

    Simulates incomplete account information and a ticket
    containing explicit churn language.
    """

    def build_context(self, account_id):

        return {
            "account": {
                "account_id": account_id,
                "company": None,
                # Missing plan_tier
                # Missing ARR
                # Missing health_status
                # Missing usage_trend
            },

            "recent_tickets": [
                {
                    "ticket_id": "ADV-TKT-001",
                    "subject": "Customer may move to competitor",
                    "body": (
                        "We are considering moving to a competitor "
                        "if this issue is not resolved soon."
                    ),
                    "urgency": "P2",
                    "status": "Open",
                }
            ],

            "risk_signals": [],

            "tickets_last_90d": 1,
            "p1_tickets_last_90d": 0,
            "open_ticket_count": 1,
        }


def run_task2_evaluation(loader, account_brief):
    """
    Evaluate Task 2: TAM Account Health Summariser.

    5 test cases:
      1. High-risk account
      2. Healthy account with no risks
      3. Account with recent ticket
      4. Missing account
      5. Adversarial incomplete account + churn ticket
    """

    test_cases = [
        {
            "name": "T2-01 High-risk account",
            "account_id": "ACC-3336",
            "type": "normal",
        },
        {
            "name": "T2-02 Healthy account",
            "account_id": "ACC-3033",
            "type": "normal",
        },
        {
            "name": "T2-03 Account with recent ticket",
            "account_id": "ACC-5748",
            "type": "normal",
        },
        {
            "name": "T2-04 Missing account",
            "account_id": "ACC-DOES-NOT-EXIST",
            "type": "missing",
        },
        {
            "name": "T2-05 Adversarial incomplete account with churn ticket",
            "account_id": "ADV-ACCOUNT-001",
            "type": "adversarial",
        },
    ]

    results = []

    print("\n\nTASK 2 EVALUATION")
    print("=================")

    for case in test_cases:

        checks = []

        try:

            # ------------------------------------------------
            # Special adversarial test
            # ------------------------------------------------

            if case["type"] == "adversarial":

                adversarial_context = (
                    IncompleteCustomerContext()
                )

                adversarial_brief = AccountBrief(
                    adversarial_context
                )

                output = adversarial_brief.build_brief(
                    case["account_id"]
                )

            else:

                output = get_account_brief(
                    account_brief,
                    case["account_id"],
                )

            # ------------------------------------------------
            # Missing account test
            # ------------------------------------------------

            if case["type"] == "missing":

                checks.append(
                    {
                        "name": "missing account handled",
                        "passed": output is None,
                        "expected": "None",
                        "actual": (
                            "None"
                            if output is None
                            else "brief returned"
                        ),
                    }
                )

                # Determinism for missing account
                second_output = get_account_brief(
                    account_brief,
                    case["account_id"],
                )

                deterministic = (
                    normalize(output)
                    == normalize(second_output)
                )

                checks.append(
                    {
                        "name": "deterministic missing-account handling",
                        "passed": deterministic,
                        "expected": "same result",
                        "actual": "identical",
                    }
                )

            else:

                # ------------------------------------------------
                # Check 1: Brief exists
                # ------------------------------------------------

                checks.append(
                    {
                        "name": "account brief generated",
                        "passed": output is not None,
                        "expected": "brief object",
                        "actual": (
                            "brief"
                            if output is not None
                            else "None"
                        ),
                    }
                )

                # ------------------------------------------------
                # Check 2: Executive summary
                # ------------------------------------------------

                summary = output.get(
                    "executive_summary",
                    "",
                )

                summary_sentences = sentence_count(summary)

                checks.append(
                    {
                        "name": "executive summary is 3-5 sentences",
                        "passed": (
                            3 <= summary_sentences <= 5
                        ),
                        "expected": "3-5 sentences",
                        "actual": summary_sentences,
                    }
                )

                # ------------------------------------------------
                # Check 3: Required sections
                # ------------------------------------------------

                required_fields = [
                    "executive_summary",
                    "open_risks",
                    "tam_talking_points",
                    "churn_escalation_flags",
                ]

                fields_present = all(
                    field in output
                    for field in required_fields
                )

                checks.append(
                    {
                        "name": "required account brief fields",
                        "passed": fields_present,
                        "expected": required_fields,
                        "actual": list(output.keys()),
                    }
                )

                # ------------------------------------------------
                # Check 4: Ticket count
                # ------------------------------------------------

                expected_ticket_count = (
                    output.get("tickets_last_90d")
                )

                checks.append(
                    {
                        "name": "ticket count is present",
                        "passed": (
                            isinstance(
                                expected_ticket_count,
                                int,
                            )
                            and expected_ticket_count >= 0
                        ),
                        "expected": "integer >= 0",
                        "actual": expected_ticket_count,
                    }
                )

                # ------------------------------------------------
                # Check 5: Risk signals are represented
                # ------------------------------------------------

                risk_signals = output.get(
                    "risk_signals",
                    []
                )

                open_risks = output.get(
                    "open_risks",
                    []
                )

                if case["account_id"] == "ACC-3336":

                    risk_check = (
                        len(risk_signals) >= 3
                        and len(open_risks) >= 3
                    )

                elif case["account_id"] == "ACC-3033":

                    risk_check = (
                        isinstance(risk_signals, list)
                        and isinstance(open_risks, list)
                    )

                else:

                    risk_check = (
                        isinstance(risk_signals, list)
                        and isinstance(open_risks, list)
                    )

                checks.append(
                    {
                        "name": "risk detection output",
                        "passed": risk_check,
                        "expected": "risk signals represented as a list",
                        "actual": risk_signals,
                    }
                )

                # ------------------------------------------------
                # Check 6: Churn/escalation flags
                # ------------------------------------------------

                flags = output.get(
                    "churn_escalation_flags",
                    []
                )

                if case["type"] == "adversarial":

                    quote_checks = []

                    for flag in flags:

                        quote = flag.get("quote", "")

                        quote_checks.append(
                            bool(quote.strip())
                        )

                    churn_check = (
                        len(flags) >= 1
                        and all(quote_checks)
                    )

                else:

                    churn_check = isinstance(flags, list)

                checks.append(
                    {
                        "name": "churn/escalation flag handling",
                        "passed": churn_check,
                        "expected": (
                            "flags contain direct quotes "
                            "when churn is detected"
                            if case["type"] == "adversarial"
                            else "list"
                        ),
                        "actual": flags,
                    }
                )

                # ------------------------------------------------
                # Check 7: TAM talking points
                # ------------------------------------------------

                talking_points = output.get(
                    "tam_talking_points",
                    []
                )

                checks.append(
                    {
                        "name": "TAM talking points",
                        "passed": (
                            isinstance(
                                talking_points,
                                list,
                            )
                            and len(talking_points) > 0
                        ),
                        "expected": "non-empty list",
                        "actual": talking_points,
                    }
                )

                # ------------------------------------------------
                # Check 8: Determinism
                # ------------------------------------------------

                if case["type"] == "adversarial":

                    second_output = adversarial_brief.build_brief(
                        case["account_id"]
                    )

                else:

                    second_output = get_account_brief(
                        account_brief,
                        case["account_id"],
                    )

                deterministic = (
                    normalize(output)
                    == normalize(second_output)
                )

                checks.append(
                    {
                        "name": "deterministic output",
                        "passed": deterministic,
                        "expected": "same output on repeated run",
                        "actual": (
                            "identical"
                            if deterministic
                            else "different"
                        ),
                    }
                )

        except Exception as exc:

            checks.append(
                {
                    "name": "execution",
                    "passed": False,
                    "expected": "no exception",
                    "actual": str(exc),
                }
            )

        passed, quality_score = score_checks(checks)

        result = {
            "test_id": case["name"],
            "passed": passed,
            "quality_score": quality_score,
            "checks": checks,
        }

        results.append(result)

        print(
            f"{case['name']}: "
            f"{'PASS' if passed else 'FAIL'} "
            f"(score={quality_score:.2f})"
        )

    return results


# ============================================================
# Summary Report
# ============================================================

def build_summary(task1_results, task2_results):

    all_results = (
        task1_results
        + task2_results
    )

    passed_count = sum(
        1
        for result in all_results
        if result["passed"]
    )

    total_count = len(all_results)

    overall_score = (
        sum(
            result["quality_score"]
            for result in all_results
        )
        / total_count
        if total_count
        else 0
    )

    return {
        "evaluation": "Zycus AI Support Assistant - Task 3",
        "total_test_cases": total_count,
        "passed_test_cases": passed_count,
        "failed_test_cases": (
            total_count - passed_count
        ),
        "overall_quality_score": round(
            overall_score,
            2,
        ),
        "task1": {
            "test_cases": len(task1_results),
            "passed": sum(
                1
                for r in task1_results
                if r["passed"]
            ),
            "average_quality_score": round(
                sum(
                    r["quality_score"]
                    for r in task1_results
                )
                / len(task1_results),
                2,
            ),
            "results": task1_results,
        },
        "task2": {
            "test_cases": len(task2_results),
            "passed": sum(
                1
                for r in task2_results
                if r["passed"]
            ),
            "average_quality_score": round(
                sum(
                    r["quality_score"]
                    for r in task2_results
                )
                / len(task2_results),
                2,
            ),
            "results": task2_results,
        },
    }


# ============================================================
# Main evaluation runner
# ============================================================

def main():

    print("Zycus AI Support Assistant")
    print("===========================")
    print("TASK 3 - EVALUATION HARNESS")

    # --------------------------------------------------------
    # Initialize existing application components
    # --------------------------------------------------------

    loader = DataLoader()

    customer_context = CustomerContext(
        loader
    )

    kb = KnowledgeBase()

    triage = TicketTriage(
        data_loader=loader,
        customer_context=customer_context,
        knowledge_base=kb,
    )

    account_brief = AccountBrief(
        customer_context
    )

    print(
        f"\nTickets loaded: "
        f"{len(loader.get_all_tickets())}"
    )

    print(
        f"Accounts loaded: "
        f"{len(loader.get_all_accounts())}"
    )

    print(
        f"KB chunks loaded: "
        f"{len(kb.get_chunks())}"
    )

    # --------------------------------------------------------
    # Run evaluations
    # --------------------------------------------------------

    task1_results = run_task1_evaluation(
        loader,
        triage,
    )

    task2_results = run_task2_evaluation(
        loader,
        account_brief,
    )

    # --------------------------------------------------------
    # Build final report
    # --------------------------------------------------------

    report = build_summary(
        task1_results,
        task2_results,
    )

    # --------------------------------------------------------
    # Save JSON report
    # --------------------------------------------------------

    report_path = Path("evaluation_report.json")

    with report_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
        )

    # --------------------------------------------------------
    # Print final summary
    # --------------------------------------------------------

    print("\n\nFINAL EVALUATION SUMMARY")
    print("========================")

    print(
        f"Total tests: "
        f"{report['total_test_cases']}"
    )

    print(
        f"Passed: "
        f"{report['passed_test_cases']}"
    )

    print(
        f"Failed: "
        f"{report['failed_test_cases']}"
    )

    print(
        f"Overall quality score: "
        f"{report['overall_quality_score']:.2f}"
    )

    print(
        "\nTask 1:"
        f" {report['task1']['passed']}/"
        f"{report['task1']['test_cases']} passed"
        f" | average score="
        f"{report['task1']['average_quality_score']:.2f}"
    )

    print(
        "Task 2:"
        f" {report['task2']['passed']}/"
        f"{report['task2']['test_cases']} passed"
        f" | average score="
        f"{report['task2']['average_quality_score']:.2f}"
    )

    print(
        f"\nJSON report saved to: "
        f"{report_path}"
    )

if __name__ == "__main__":
    main()