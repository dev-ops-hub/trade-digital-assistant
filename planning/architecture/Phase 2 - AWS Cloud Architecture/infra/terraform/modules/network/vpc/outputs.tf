output "vpc_id" {
  value = aws_vpc.this.id
}

output "ingress_subnet_ids" {
  value = aws_subnet.ingress[*].id
}

output "app_subnet_ids" {
  value = aws_subnet.app[*].id
}

output "data_subnet_ids" {
  value = aws_subnet.data[*].id
}

output "endpoints_subnet_ids" {
  value = aws_subnet.endpoints[*].id
}

output "alb_security_group_id" {
  value = aws_security_group.alb.id
}

output "app_security_group_id" {
  value = aws_security_group.app.id
}

output "data_security_group_id" {
  value = aws_security_group.data.id
}

output "endpoints_security_group_id" {
  value = aws_security_group.endpoints.id
}

output "app_route_table_ids" {
  value = aws_route_table.app[*].id
}
