variable "project_id" {
  description = "Google Cloud project ID that hosts the Cloud Run service."
  type        = string
}

variable "cloud_run_host" {
  description = "Hostname from the deployed Cloud Run service URL, without scheme or path."
  type        = string
}

variable "notification_channels" {
  description = "Optional Cloud Monitoring notification channel resource names."
  type        = list(string)
  default     = []
}
