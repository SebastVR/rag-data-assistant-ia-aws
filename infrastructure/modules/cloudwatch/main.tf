variable "project_name" { type = string }
variable "environment" { type = string }
variable "alarm_email" { type = string }
variable "state_machine_name" { type = string }

data "aws_region" "current" {}

resource "aws_sns_topic" "alarms" {
  name = "${var.project_name}-${var.environment}-alarms"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "${var.project_name}-${var.environment}-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric",
        properties = {
          title = "Step Functions Success/Failure",
          region = data.aws_region.current.name,
          metrics = [
            ["RAG/Pipeline", "PipelineSuccess"],
            ["RAG/Pipeline", "PipelineFailure"]
          ]
        }
      }
    ]
  })
}

resource "aws_cloudwatch_metric_alarm" "pipeline_failure" {
  alarm_name          = "${var.project_name}-${var.environment}-pipeline-failure"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "PipelineFailure"
  namespace           = "RAG/Pipeline"
  period              = 300
  statistic           = "Sum"
  threshold           = 0
  alarm_actions       = [aws_sns_topic.alarms.arn]
}
