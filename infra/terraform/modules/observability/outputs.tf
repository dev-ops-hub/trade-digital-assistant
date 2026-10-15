output "alb_access_log_group_name" {
  value = aws_cloudwatch_log_group.alb_access_logs.name
}

output "dashboard_name" {
  value = aws_cloudwatch_dashboard.this.dashboard_name
}

output "cloudtrail_arn" {
  value = aws_cloudtrail.this.arn
}

output "guardduty_detector_id" {
  value = aws_guardduty_detector.this.id
}

output "backup_plan_id" {
  value = aws_backup_plan.this.id
}

output "alarm_topic_arn" {
  value = aws_sns_topic.alarms.arn
}
