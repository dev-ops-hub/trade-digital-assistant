variable "domain_name" {
  description = "Public domain name for the hosted application (e.g. app.example.com)."
  type        = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
