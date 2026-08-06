locals {
  services = toset([
    "aiplatform.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
  ])
}

resource "google_project_service" "apis" {
  for_each           = local.services
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "agent" {
  account_id   = "incident-triage-agent"
  display_name = "Incident Triage Agent"
}

resource "google_secret_manager_secret" "agent_config" {
  secret_id = "incident-triage-agent-config"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_iam_member" "agent_access" {
  secret_id = google_secret_manager_secret.agent_config.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent.email}"
}

resource "google_cloud_run_v2_service" "agent" {
  name     = "incident-triage-agent"
  location = var.region

  template {
    service_account = google_service_account.agent.email
    containers {
      image = var.image
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_GENAI_USE_VERTEXAI"
        value = "true"
      }
      env {
        name = "AGENT_CONFIG"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.agent_config.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  depends_on = [google_project_service.apis]
}

output "service_uri" {
  value = google_cloud_run_v2_service.agent.uri
}
