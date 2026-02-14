from prometheus_client import Counter, Histogram

DECISION_COUNTER = Counter(
    "bnpl_decision_total", 
    "Total number of credit decisions made",
    ["status"]
)

CREDIT_LIMIT_DISTRIBUTION = Histogram(
    "bnpl_credit_limit_distribution",
    "Distribution of credit limits granted in cents",
    buckets=[0, 10000, 20000, 30000, 40000, 50000, 60000]
)

RISK_SCORE_HISTOGRAM = Histogram(
    "bnpl_risk_score_value",
    "Distribution of calculated risk scores",
    buckets=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status"]
)
