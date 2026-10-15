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
