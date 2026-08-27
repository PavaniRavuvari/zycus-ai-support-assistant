# Zycus AI Support Assistant

An AI-assisted support operations system developed for the **US Delivery Internship Technical Task Round**.

The solution automates support ticket triage, knowledge-base retrieval, customer context analysis, churn and escalation detection, first-response drafting, and systematic evaluation of the implemented workflows.

---

## Overview

The **Zycus AI Support Assistant** is designed to help support and account teams process customer issues consistently and efficiently.

The system combines:

- Rule-based ticket classification
- Knowledge-base retrieval
- Customer/account context enrichment
- Customer-risk signal detection
- Churn and escalation analysis
- Automated first-response drafting
- Evaluation and regression testing
- Production-readiness considerations

The implementation uses the provided synthetic dataset containing:

- **500 support tickets**
- **50 customer accounts**
- **46 knowledge-base chunks**

All data supplied for the task is synthetic.

---

# Task 1 — AI Support Ticket Triage

The ticket triage pipeline analyzes incoming support tickets and produces a structured support recommendation.

## Capabilities

For each ticket, the system:

1. Identifies the **product**
2. Classifies the **issue category**
3. Determines the **urgency**
4. Provides **classification reasoning**
5. Searches the knowledge base for relevant information
6. Identifies a **known issue** when applicable
7. Recommends the appropriate **responder team**
8. Generates a **draft first response**
9. Handles raw or incomplete ticket inputs

## Sample Run — Task 1

Run:

```bash
python -m app.main

Example output:

Product: CloudSync
Category: Integration
Urgency: P2

Recommended Responder Team:
Integration Support

Known Issue:
cloudsync.md | Integrations

Draft First Response:
Hi, thank you for contacting support regarding
'CloudSync webhook is failing'. We have reviewed
your request and routed it to Integration Support.

The system also provides classification reasoning and returns relevant knowledge-base matches with retrieval scores.
```

---

# Task 2 — Customer Context & Churn Analysis

The customer-context pipeline enriches support workflows with account-level information and identifies potential customer-risk signals.

Capabilities

The system can:

* Retrieve customer account information
* Retrieve ticket history
* Identify tickets from the most recent 90-day period
* Count recent P1 tickets
* Count currently open tickets
* Detect account health signals
* Detect declining or inactive usage
* Identify competitor/churn signals
* Identify cancellation and escalation language
* Generate an executive account summary
* Identify open risks and flagged issues
* Generate recommended TAM talking points
* Handle missing account records gracefully
Sample Run — Task 2

Run:

python -m app.main

Example account analysis:

Account ID: ACC-3336
Company: Omni Consumer Products
Plan: Business
ARR: $500,000
Health: At Risk
Usage Trend: Inactive

Risk Signals:
- Customer health is At Risk
- Customer usage is Inactive
- Customer is considering a competing vendor

Churn / Escalation Flags:
- Escalation note: 3 consecutive P1 tickets in the last 30 days
- Escalation note: Decision maker considering competing vendor evaluation

Recommended TAM Talking Points:
- Review recent ticket activity
- Review customer-risk signals and follow-up actions
- Discuss product adoption and customer usage
- Discuss identified churn/escalation signals

The system also handles missing account records gracefully without crashing.

Risk Signals

The system can identify signals such as:

* At-risk account health
* Churning account status
* Declining usage
* Inactive usage
* Competing vendor evaluation
* Churn-related language
* Possible cancellation
* Customer frustration
* Response-time concerns
* Customer champion departure
* Churn & Escalation Handling

Account-level escalation notes and ticket-level churn/escalation language are handled separately.

When a ticket contains potential churn or escalation language, the system records:

The type of risk
The reason for the flag
The ticket ID
A direct quote from the ticket as supporting evidence

This makes the risk detection more explainable and auditable.

# Task 3 — Evaluation Harness

A dedicated evaluation harness is implemented to systematically test both Task 1 and Task 2.

The evaluation framework provides:

* Multiple test cases for each task
Expected outputs and acceptance criteria
Rule-based validation
Pass/fail results
Quality scores between 0 and 1
Adversarial test cases
Regression testing
JSON evaluation reporting
Evaluation Coverage

Task 1

* Five test cases are included covering different ticket scenarios and an adversarial raw ticket with incomplete metadata.

Task 2

* Five test cases are included covering different account-risk scenarios, missing accounts, recent ticket activity, and an adversarial incomplete-account scenario.

Evaluation Result

The current evaluation suite reports:

Total tests: 10
Passed: 10
Failed: 0
Overall quality score: 1.00

Task 1: 5/5 passed | average score = 1.00
Task 2: 5/5 passed | average score = 1.00

The detailed evaluation results are stored in:

evaluation_report.json

Run the evaluation with:

python -m app.evaluation

# Task 4 — Production Design Note

Production considerations are documented in:

* DESIGN_NOTE.md

The design note covers all four required areas.

* Failure Modes

Identifies the top production failure scenarios, how they could be detected, and appropriate mitigation strategies.

* Latency vs Quality

Documents a concrete trade-off between response speed and output quality and explains what would change if latency became the primary constraint.

* Data Sensitivity

Explains how the system handles customer and ticket information that may contain sensitive data and how unnecessary exposure to external APIs can be avoided.

* Scaling

Discusses how the solution would behave with increased ticket volume, what could become a bottleneck first, and possible scaling approaches.

## Architecture

The main processing flow is:

                   ┌─────────────────┐
                   │  Support Ticket │
                   └────────┬────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │  Ticket Triage  │
                   │  Classification │
                   └────────┬────────┘
                            │
              ┌─────────────┴─────────────┐
              │                           │
              ▼                           ▼
     ┌─────────────────┐         ┌─────────────────┐
     │  Knowledge Base │         │ Customer Context│
     │    Retrieval    │         │    & Risk       │
     └────────┬────────┘         └────────┬────────┘
              │                           │
              └─────────────┬─────────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │ Support / TAM   │
                   │ Recommendations │
                   └────────┬────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │ Draft Response  │
                   │ & Account Brief │
                   └─────────────────┘

The evaluation harness runs independently against the Task 1 and Task 2 workflows to verify expected behavior and detect regressions.

## Project Structure
```
zycus-ai-support-assistant/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── triage.py
│   ├── kb_retriever.py
│   ├── customer_context.py
│   ├── account_health.py
│   ├── account_brief.py
│   ├── data_loader.py
│   └── evaluation.py
│
├── data/
│   ├── tickets.json
│   └── accounts.json
│
├── knowledge-base/
│   ├── products/
│   │   ├── databridge-pro.md
│   │   ├── cloudsync.md
│   │   ├── analyticshub.md
│   │   ├── securevault.md
│   │   └── workflowengine.md
│   │
│   ├── troubleshooting/
│   │   ├── authentication-sso.md
│   │   └── performance-and-integrations.md
│   │
│   ├── billing/
│   │   └── billing-and-plans.md
│   │
│   └── onboarding/
│       └── onboarding-guide.md
│
├── evaluation_report.json
├── DESIGN_NOTE.md
├── DATA_SCHEMA.md
├── README.md
├── requirements.txt
├── verify_dataset.py
├── .env.example
└── .gitignore
```
## Data Handling

The project uses the synthetic dataset supplied for the technical task.

The dataset contains:

500 support tickets
50 customer accounts
Knowledge-base documentation

The implementation does not assume that every ticket has a corresponding account record.

Missing account IDs are handled gracefully instead of causing the application to fail.

The supplied dataset also contains intentionally ambiguous ticket information to test edge-case handling.

## Running the Project
1. Install Dependencies
pip install -r requirements.txt
2. Verify the Dataset
python verify_dataset.py
3. Run the Main Application
python -m app.main

  The main application demonstrates:

-Ticket triage
-Knowledge-base retrieval
-Customer context
-Customer risk analysis
-Raw ticket handling
-Account briefing
-Churn/escalation validation

4. Run the Evaluation Harness
python -m app.evaluation

The evaluation harness executes the complete test suite and generates:

evaluation_report.json
Environment Variables

The repository includes an .env.example file showing the required environment variable format without exposing real credentials.

Example:

```
OPENAI_API_KEY=your_api_key_here

Never commit real API keys or secrets to the repository.

Key Design Principles
1. Deterministic and Reproducible

The implementation uses deterministic processing so that the same input produces consistent results and can be reliably evaluated.

2. Graceful Handling of Incomplete Data

Missing account records and incomplete ticket metadata are handled without crashing the application.

3. Explainable Classification

Ticket classifications include reasoning so support teams can understand why a product, category, or urgency was selected.

4. Knowledge-Grounded Responses

Relevant knowledge-base content is retrieved and used to support the recommended response.

5. Explainable Risk Detection

Risk signals and churn/escalation flags include supporting information, including direct ticket quotes where applicable.

6. Separation of Ticket and Account Risk

Ticket-level churn/escalation language is treated separately from account-level escalation notes to avoid incorrectly attributing account-level concerns to individual tickets.

7. Evaluation-Driven Development

The evaluation harness provides repeatable tests, acceptance criteria, pass/fail results, and quality scores for the implemented workflows.
```

## Technologies
```
Python
JSON-based synthetic datasets
Markdown knowledge base
Rule-based classification
Knowledge-base retrieval
Customer risk detection
Automated response drafting
Automated evaluation and regression testing
Validation Summary
```

The current implementation successfully passes the complete evaluation suite:

Area	Result
```
Task 1 Evaluation	5/5
Task 2 Evaluation	5/5
Total Tests	10
Tests Passed	10
Tests Failed	0
Overall Quality Score	1.00
Documentation
File	Purpose
README.md	Project overview, architecture, setup, and usage
DATA_SCHEMA.md	Dataset schema documentation
DESIGN_NOTE.md	Production design considerations
evaluation_report.json	Automated evaluation results
.env.example	Example environment variable configuration
requirements.txt	Python dependencies
```
## Submission Summary

This repository contains the completed implementation for all four technical-task requirements:

Task	Implementation

* Task 1	AI Support Ticket Triage
* Task 2	Customer Context & Churn/Escalation Analysis
* Task 3	Evaluation Harness
* Task 4	Production Design Note

The solution was validated using the provided synthetic dataset and currently achieves a 1.00 overall evaluation quality score with 10/10 tests passing.

Author

Pavani Ravuvari

Developed as part of the Zycus US Delivery Internship Technical Task Round.

Disclaimer

All customer, account, ticket, and company information in the dataset is synthetic and provided solely for the technical task.
