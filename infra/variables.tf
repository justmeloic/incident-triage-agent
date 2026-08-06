variable "project_id" {
  description = "Google Cloud project that hosts the agent."
  type        = string
}

variable "region" {
  description = "Google Cloud deployment region."
  type        = string
  default     = "us-central1"
}

variable "image" {
  description = "Immutable container image URI deployed to Cloud Run."
  type        = string
}
