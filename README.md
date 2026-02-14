# 🏦 gerald-gateway

> A BNPL approval microservice for Gerald, balancing revenue growth with default risk through data-driven credit decisions.

---

## 📌 Table of Contents

- [Introduction & Value Proposition](#-introduction--value-proposition)
- [Business Logic & Risk Engine](#-business-logic--risk-engine)
- [Technical Architecture & Key Decisions](#-technical-architecture--key-decisions)
- [Infrastructure as Code (Terraform)](#%EF%B8%8F-infrastructure-as-code-terraform)
- [How to Run](#-how-to-run)
- [Trade-offs & Future Improvements](#-trade-offs--future-improvements)

---

## 💡 Introduction & Value Proposition

Gerald is a zero-fee fintech that earns revenue **only** when users shop through its marketplace. This creates a fundamental business tension:

| Goal             | Metric          | Risk of Going Too Far                                             |
| ---------------- | --------------- | ----------------------------------------------------------------- |
| **Grow Revenue** | ↑ Approval Rate | Approving risky users → defaults → financial loss                 |
| **Manage Risk**  | ↓ Default Rate  | Being too conservative → no revenue → users leave for competitors |

`gerald-gateway` is the decision engine that sits at the center of this tension. It ingests a user's **90-day banking history**, calculates a composite risk score, and outputs a binary approve/reject decision along with a progressive credit limit - all in a single API call.

### Tech Stack

| Layer           | Technology                                   |
| --------------- | -------------------------------------------- |
| **Language**    | Python 3.10+                                 |
| **Framework**   | FastAPI + Uvicorn (ASGI)                     |
| **Database**    | PostgreSQL 17 + SQLAlchemy 2.x (async)       |
| **HTTP Client** | httpx (async)                                |
| **Logging**     | Loguru (structured JSON) + Uvicorn intercept |
| **Metrics**     | prometheus-client (manual instrumentation)   |
| **Infra**       | Docker Compose, Terraform (Datadog monitors) |
| **Testing**     | pytest + pytest-asyncio + respx + aiosqlite  |

---

## 🧠 Business Logic & Risk Engine

### 🛡️ Risk Strategy: "Prudent Growth"

The scoring thresholds were calibrated with a **Moderate Risk** philosophy. We aim to capture two specific user behaviors:

1.  **Reward Stability:** Users who demonstrate a "financial cushion" (ADB > $1000, ISR > 1.1) are aggressively rewarded with higher limits to encourage loyalty.
2.  **Penalize Disorganization:** We apply a strict penalty for **recent** instability (NSF/Overdrafts). A user who cannot manage their current bank account is highly likely to default on a new loan.
3.  **Reject Unknown Risk:** Users with **zero transaction history** are rejected. Without data points (ADB and ISR), the risk model cannot calculate a score, and this is a way to prevent blind lending.

### How the Score is Calculated

The risk engine evaluates three core factors derived from the user's 90-day transaction history:

```
┌──────────────────────────────────────────────────────────────────┐
│                     RISK SCORING PIPELINE                        │
│                                                                  │
│  Bank API (90 days) ──► Filter ──► Calculate Factors ──► Score   │
│                                                                  │
│  Factors:                                                        │
│    1 Average Daily Balance (ADB)                                 │
│    2 Income/Spend Ratio (ISR)                                    │
│    3 NSF/Overdraft Count                                         │
│                                                                  │
│  Score (0-100) ──► Decision Table ──► Approve/Reject + Limit     │
└──────────────────────────────────────────────────────────────────┘
```

#### 1 Average Daily Balance (ADB)

The ADB measures financial stability over 90 days. **Crucially, we use a "carry forward" strategy**: on days with no transactions, the balance from the previous day is carried over. This avoids artificially deflating the average on weekends/holidays and provides a more realistic picture of the user's actual financial position.

```python
# Simplified logic (see app/services/risk_scoring/logic.py)
for each day in 90-day window:
    if day has transactions → use that day's balance
    else                    → carry forward the previous day's balance

ADB = sum(all daily balances) / 90
```

**Why this matters:** A user who gets paid monthly may have zero transactions on 28 out of 30 days. Without carry forward, their average balance would collapse to near zero - a false negative that would reject an otherwise healthy user.

#### 2 Income/Spend Ratio (ISR)

```
ISR = Total Credits / Total Debits
```

| ISR Value   | Signal                                                       |
| ----------- | ------------------------------------------------------------ |
| `> 1.1`     | User earns significantly more than they spend → **low risk** |
| `1.0 – 1.1` | Tight margin, but sustainable → **moderate risk**            |
| `< 1.0`     | Spending exceeds income → **high risk**                      |

**Why 1.1 and not 1.0?** A ratio of exactly 1.0 means the user is spending every cent they earn. While not technically negative, it leaves zero buffer for unexpected expenses. The 10% margin acts as a safety cushion.

#### 3 NSF/Overdraft Count

Counts transactions where:

- `nsf: true` (Non-Sufficient Funds flag from the bank), **or**
- `balance_cents < 0` (actual overdraft)

**Why this is a hard signal:** NSF events indicate the user has _already_ failed to meet existing financial obligations. Each NSF applies a `-2 point` penalty because recent instability is a stronger predictor of near-term default than historical patterns.

### Score Composition

```
Score = 0  (start)
      + Balance Component     (-10 to +40 pts)
      + Income/Spend Component (-10 to +40 pts)
      - NSF Penalty            (-2 pts per event)

Final Score = clamp(score, 0, 100)
```

| ADB (cents)     | Points | Rationale                         |
| --------------- | ------ | --------------------------------- |
| `> $1,000`      | +70    | Strong cushion, very stable       |
| `$500 – $1,000` | +40    | Moderate stability                |
| `$100 – $500`   | +10    | Thin margin, proceed with caution |
| `<= $0`         | -10    | Living paycheck to paycheck       |

| ISR         | Points | Rationale                                |
| ----------- | ------ | ---------------------------------------- |
| `> 1.1`     | +40    | Healthy surplus, strong ability to repay |
| `1.0 – 1.1` | +20    | Breakeven, moderate ability to repay     |
| `< 1.0`     | -10    | Net negative, high default risk          |

### Decision Table (Score → Credit Limit)

The credit limit is **progressive** - it starts low and increases with the score. This mitigates risk for lower-confidence users while still allowing them to enter the funnel (and build trust for future increases).

| Score Range | Decision    | Credit Limit | Why                                           |
| ----------- | ----------- | ------------ | --------------------------------------------- |
| `0 – 9`     | ❌ Rejected | $0           | Too risky - likely to default immediately     |
| `10 – 19`   | ✅ Approved | $100         | Minimum viable limit to test the relationship |
| `20 – 29`   | ✅ Approved | $200         | Some positive signals, small exposure         |
| `30 – 39`   | ✅ Approved | $300         | Moderate confidence                           |
| `40 – 59`   | ✅ Approved | $400         | Good profile, standard limit                  |
| `60 – 79`   | ✅ Approved | $500         | Strong profile                                |
| `80 – 100`  | ✅ Approved | $600         | Excellent - max limit for new users           |

> **Note:** The granted amount is always `min(amount_requested, credit_limit)`. A user with a $400 limit requesting $300 gets $300. A user with a $200 limit requesting $500 gets $200.

### Repayment Plan

Upon approval, the service automatically creates a **4-installment repayment plan** with monthly due dates:

```
Installment Amount = amount_granted / 4
Due Dates: [T+1 month, T+2 months, T+3 months, T+4 months]
```

---

### 🔄 Resilience: Transactional Outbox Pattern

**Problem:** After approving a loan, we must notify the Ledger service. If the HTTP call to the Ledger fails (network timeout, service down), we risk creating an approved loan that the Ledger doesn't know about - a consistency violation.

**Solution:** We use a **Transactional Outbox** pattern via the `outbound_webhook` table:

```sql
CREATE TABLE outbound_webhook (
    id UUID PRIMARY KEY,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    target_url TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    attempts INT DEFAULT 0,
    last_attempt_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**How it works:**

1. When a loan is approved, the decision, plan, installments, **and** the outbound webhook row are all persisted in the **same database transaction**.
2. A `BackgroundTask` (FastAPI) picks up the webhook and sends it asynchronously to the Ledger.
3. If the HTTP call succeeds → status is updated to `sent`.
4. If it fails → status is set to `failed`, `attempts` is incremented, and the row remains in the table for a future retry worker to process.

**Why not just call the Ledger directly?** Because the Ledger notification is a side effect. If the HTTP call fails mid-request, we'd have to rollback the entire decision - or worse, we'd have an orphaned decision. The outbox pattern decouples persistence from delivery, achieving **eventual consistency** without risking data loss.

### 📊 Observability

The service implements Rate, Errors, and Duration as the baseline for technical observability, extended with domain-specific business metrics.

#### Technical Metrics (System Health)

| Metric                          | Type      | Labels                     | Purpose                         |
| ------------------------------- | --------- | -------------------------- | ------------------------------- |
| `http_requests_total`           | Counter   | `method`, `path`, `status` | Request rate + error rate (5xx) |
| `http_request_duration_seconds` | Histogram | `method`, `path`           | Latency distribution            |

#### Business Metrics (Product Health)

| Metric                           | Type      | Labels   | Purpose                               |
| -------------------------------- | --------- | -------- | ------------------------------------- |
| `bnpl_decision_total`            | Counter   | `status` | Approval vs. rejection rate over time |
| `bnpl_credit_limit_distribution` | Histogram | -        | Distribution of credit limits aproved |
| `bnpl_risk_score_value`          | Histogram | -        | Distribution of computed risk scores  |

**Why business metrics matter:** A service can be "healthy" (0% error rate, low latency) but still be broken from a business perspective. If a bug in the scoring logic causes 100% rejections, the technical metrics won't catch it. `bnpl_decision_total{status="approved"}` drops to zero → the Datadog alert fires → on-call is paged.

All metrics are exposed at `GET /metrics` in Prometheus exposition format.

### 🪵 Structured Logging with Traceability

Every log line in production is a **JSON object** (via Loguru's `serialize=True` mode), enriched with:

| Field         | Source                        | Purpose                                  |
| ------------- | ----------------------------- | ---------------------------------------- |
| `request_id`  | `X-Request-ID` header or UUID | Correlate all logs from a single request |
| `user_id`     | Request body / ContextVar     | Identify which user the operation is for |
| `event`       | Middleware / handler          | Machine-parseable event category         |
| `duration_ms` | Middleware                    | Performance tracking per request         |

**Implementation detail:** We use Python's `contextvars` to inject `request_id` and `user_id` into every log automatically - even in deeply nested service calls. The `InterceptHandler` redirects Uvicorn's and FastAPI's native logs into Loguru, so the entire log stream is unified and structured.

```python
# Example log output (production, JSON mode)
{
  "text": "127.0.0.1:52340 - \"POST /v1/decision/\" 200 OK",
  "record": {
    "extra": {
      "request_id": "a1b2c3d4-...",
      "user_id": "user_good",
      "event": "http_request",
      "duration_ms": 142.37
    }
  }
}
```

---

## 🛡️ Infrastructure as Code (Terraform)

Two Datadog monitors are configured via Terraform (`terraform/monitors.tf`), each targeting a different class of production failure:

### 1. Technical Health - Error Rate Monitor

```hcl
resource "datadog_monitor" "error_rate" {
  name  = "${var.service_name} - Error rate >2% (5m)"
  query = "sum(last_5m):sum:http_requests_total{status:5*}.as_count()
           / sum:http_requests_total{*}.as_count() * 100 > 2"
}
```

**What it catches:** Infrastructure failures - database down, Bank API unreachable, unhandled exceptions. If more than 2% of requests result in 5xx over a 5-minute window, this fires.

**Why 2%?** A threshold of 0% would be too noisy (one transient error triggers an alert). 2% allows for occasional hiccups while still catching systemic issues before they impact a significant number of users.

### 2. Business Health - Approval Rate Drop

```hcl
resource "datadog_monitor" "approval_rate_drop" {
  name  = "${var.service_name} - Approval rate drop >20% vs 24h"
  query = "... approval_rate(last_5m) < approval_rate(last_24h) * 0.8"
}
```

**What it catches:** Silent bugs and market anomalies. Scenarios include:

| Scenario                            | Alert? | Why                                            |
| ----------------------------------- | ------ | ---------------------------------------------- |
| New deploy introduces a scoring bug | ✅     | Score calculation breaks → rejections spike    |
| Bank API starts returning bad data  | ✅     | Missing transactions → low ADB → false rejects |
| Macro-economic event (recession)    | ✅     | Genuine user quality decline → warrants review |
| Normal seasonal variation           | ❌     | Within 20% band, no alert                      |

**Why compare against 24h baseline?** A fixed threshold (e.g., "alert if approval rate < 60%") wouldn't work because approval rates are inherently dynamic. By comparing against a rolling 24h average, we detect _relative_ drops - which are far more likely to indicate a problem.

---

## 🚀 How to Run

### Prerequisites

- Docker & Docker Compose
- Python 3.10+ (for local development without Docker)
- PostgreSQL 17 (via Docker)

### Option A: Run via Docker (Full Stack)

This will start the Application, Database, Bank Mock, and Ledger Mock.

```bash
# Copy environment variables
cp .env.example .env

# Start all services
docker compose up --build
```

The API will be available at [http://localhost:8000](http://localhost:8000).

### Option B: Local Development

Run the infrastructure (DB + Mocks) in Docker, but run the application code locally for debugging.

#### 1. Start Infrastructure (Database + Mocks)

```bash
# Copy environment variables
cp .env.example .env

# Start dependencies only
docker compose up db bank ledger -d
```

#### 2. Run the Application

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the service
make dev
```

### 3. Run Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Install dev dependencies
pip install -r requirements-dev.txt

# Run all tests
make test-all

# Run only unit tests
make test-unit

# Run only integration tests
make test-integration
```

### 4. Explore

| Resource               | URL                                                              |
| ---------------------- | ---------------------------------------------------------------- |
| **Swagger UI**         | [http://localhost:8000/docs](http://localhost:8000/docs)         |
| **Prometheus Metrics** | [http://localhost:8000/metrics/](http://localhost:8000/metrics/) |
| **Health Check**       | [http://localhost:8000/health/](http://localhost:8000/health/)   |

---

## ⚖️ Trade-offs & Future Improvements

This service was built as an MVP to demonstrate core BNPL logic. To scale this to production with millions of users, several architectural trade-offs would need to be revisited:

### 1. Authentication & Security

- **Current:** The API accepts any request. `user_id` is trusted from the payload.
- **Future:** Implement **OAuth2 / JWT** middleware. The gateway should validate a token signed by an Identity Provider (IdP) to ensure the caller is authorized to request credit for that `user_id`.

### 2. Idempotency

- **Current:** If the client retries the `POST /decision` call due to a network timeout, we might generate a second loan plan.
- **Future:** Implement an **Idempotency Key** mechanism (e.g., passing a `Idempotency-Key` header). The service would check Redis to see if this key was already processed and return the original decision instead of creating a duplicate debt.

### 3. Database Performance & Analytics

- **Current:** We load 90 days of transactions into Python memory to calculate ADB and Ratios. This is O(N) and fine for ~1000 transactions.
- **Future:** As history grows (e.g., 6 months or 1 year), fetching all rows becomes slow. We would move the heavy lifting to the database using **SQL Aggregations**.

### 4. Risk Engine Flexibility

- **Current:** Rules are hardcoded in `DECISION_TABLE`. A rule change requires a code deploy.
- **Future:** Extract rules to a **Rule Engine** (like simple JSON-based logic stored in DB). This would allow Risk Analysts to change thresholds in real-time without engineering involvement.

### 5. Caching

- **Current:** Every decision hits the Bank API.
- **Future:** Implement **Redis Caching** for the Bank API response with a short TTL. If the user applies twice in a row, we save a slow external call.

---
