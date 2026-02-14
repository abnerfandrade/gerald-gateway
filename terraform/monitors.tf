terraform {
  required_providers { datadog = { source = "DataDog/datadog", version = "~> 3.40" } }
}
provider "datadog" {
  api_key = var.datadog_api_key
  app_key = var.datadog_app_key
}
resource "datadog_monitor" "error_rate" {
  name    = "${var.service_name} - Error rate >2% (5m)"
  type    = "query alert"
  query   = "sum(last_5m):sum:http_requests_total{status:5*}.as_count() / sum:http_requests_total{*}.as_count() * 100 > 2"
  message = "High error rate detected for ${var.service_name}."
  tags    = ["service:${var.service_name}", "team:bnpl"]
  notify_no_data      = false
  require_full_window = true
}
resource "datadog_monitor" "approval_rate_drop" {
  name    = "${var.service_name} - Approval rate drop >20% vs 24h"
  type    = "query alert"
  query   = "sum(last_5m):sum:bnpl_decision_total{status:approved}.as_count() / sum(last_5m):sum:bnpl_decision_total{*}.as_count() < (avg(last_24h):sum:bnpl_decision_total{status:approved}.as_count() / avg(last_24h):sum:bnpl_decision_total{*}.as_count()) * 0.8"
  message = "Approval rate dropped >20% vs 24h baseline."
  tags    = ["service:${var.service_name}", "team:bnpl"]
  notify_no_data      = false
  require_full_window = true
}