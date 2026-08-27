# Task 4 — Design Note

## 1. Failure Modes

The top three production failure modes for this solution are incorrect ticket classification, incomplete account data, and incorrect churn or escalation detection.

### 1.1 Incorrect Ticket Classification

A ticket may contain ambiguous language, missing metadata, or terminology that the classifier does not recognize. This could result in an incorrect product, category, urgency, or responder-team recommendation.

The evaluation harness from Task 3 helps detect this problem through normal and adversarial test cases. In production, this can be mitigated by validating required fields, using confidence thresholds, and sending low-confidence cases for human review instead of automatically acting on them.

### 1.2 Incomplete or Inconsistent Account Data

Account records may have missing health status, usage information, ARR, or escalation notes. This could result in an incomplete or misleading account brief.

The solution should validate important account fields before generating the brief and use safe defaults such as "Unknown" rather than inventing information. Missing-data scenarios should also remain part of the evaluation suite so that future code changes do not introduce regressions.

### 1.3 Incorrect Churn or Escalation Detection

Keyword-based detection can produce false positives or miss signals expressed using unexpected language. For example, a ticket may contain the word "competitor" without actually indicating that the customer intends to leave.

The current implementation reduces this risk by checking ticket and account escalation information and retaining the reason for every detected signal. Where a ticket-level signal is detected, the system also preserves the direct ticket quote so that the TAM can verify the evidence.

In production, this could be improved with contextual classification or an LLM-based judge while retaining rule-based checks as a safety layer.

---

## 2. Latency vs Quality

One concrete trade-off in this solution is using deterministic, primarily rule-based processing instead of making multiple LLM calls for every ticket and account.

This improves response speed, reduces API cost, and makes the output reproducible for the same input. Deterministic processing is also useful for the evaluation harness because the same input can be tested repeatedly against the same expected behavior.

The trade-off is that rule-based logic may not understand ambiguous language as well as a more advanced language model. If latency became the hard constraint, I would keep the local rule-based pipeline and optimize data access rather than adding more model calls.

The main optimizations would be caching frequently requested account information, indexing tickets by account ID and creation date, and avoiding repeated scans of the complete ticket dataset.

---

## 3. Data Sensitivity

Ticket and account data may contain personally identifiable information (PII), so sensitive information should not be unnecessarily sent to external APIs.

The current solution operates primarily on the local mock dataset. Account and ticket information is processed locally by the application rather than being sent to an external API for every request. This reduces the risk of exposing customer information outside the application.

If an external LLM or API were introduced in production, the system should minimize the information sent to it. Unnecessary PII such as names, email addresses, phone numbers, or other personal identifiers should be redacted or replaced with placeholders before the request is made.

Only the fields required for classification or summarisation should be sent. API access should also use authentication, encryption, appropriate access controls, and suitable data-retention policies. Sensitive raw ticket content should not be written to application logs unnecessarily.

---

## 4. Scaling

The current mock dataset contains hundreds of tickets, and the solution performs operations such as retrieving account history, filtering tickets from the last 90 days, and evaluating ticket information.

With 10× the current ticket volume, the system would still work functionally, but performance would become the main concern. The first issue would likely be repeated linear scans of the ticket dataset.

For example, retrieving recent tickets currently involves examining the tickets associated with an account and comparing their timestamps with the 90-day cutoff. As the dataset grows, repeated searches and processing would increase response time.

The first improvement would be to index tickets by `account_id` and `created_at`. This would allow the application to retrieve an account's recent tickets more efficiently instead of repeatedly scanning unnecessary records.

Caching could also be introduced for frequently requested account briefs. For larger production workloads, the JSON-based mock data could be replaced with a database containing appropriate indexes.

The evaluation harness from Task 3 should continue to run as a regression suite after these scaling changes. This ensures that performance improvements do not change the expected classification, account-summary, or risk-detection behavior.

---

## Conclusion

The solution is designed to prioritize deterministic behavior, explainable risk detection, and safe handling of customer information. The evaluation harness provides a quality gate for detecting regressions, while indexing, caching, and database-backed storage would allow the design to scale to larger production workloads.