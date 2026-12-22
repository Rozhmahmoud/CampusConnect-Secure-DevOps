# CampusConnect — Secure DevOps Project Report

## 1. Project overview
CampusConnect is a Flask application for university event registration. Students can create accounts, browse events, book places and view their own bookings. Administrators can access a protected dashboard. The existing SSD security controls are retained.

## 2. Secure DevOps pipeline
The project uses GitHub Actions to automate quality and security checks. On pushes and pull requests to `main`, the workflow checks out the repository, installs Python dependencies, runs the pytest suite, builds a Docker image and scans it with Trivy for HIGH and CRITICAL vulnerabilities. A push to `main` publishes the image to GitHub Container Registry only after the test and image-scan jobs pass.

## 3. Container security
The Dockerfile uses a slim Python base image, installs only the declared requirements, copies only the application code/templates/static assets, and runs the application as a dedicated non-root user (UID 10001). `.dockerignore` excludes `.env`, local databases, logs, evidence and caches so they are not copied into the image.

## 4. Multi-container and least-privilege design
The Compose file runs the application with a named data volume. Only the application port is published, and it is bound to `127.0.0.1` for local coursework use. The container uses a read-only root filesystem, a temporary `/tmp`, dropped Linux capabilities and `no-new-privileges`. The application runs as a non-root user.

## 5. Kubernetes deployment
The Kubernetes manifests define a Deployment, ClusterIP Service and PersistentVolumeClaim. The Pod runs as non-root, drops all capabilities, uses RuntimeDefault seccomp, disables service-account token mounting, uses a read-only root filesystem, and defines readiness/liveness probes and resource requests/limits.

The Deployment intentionally uses one replica. CampusConnect currently stores data in SQLite, a local file database. Multiple independent Pods would not safely share the same database state. To scale horizontally, the application should first migrate to PostgreSQL or another shared database and use a shared rate-limit store.

## 6. Secrets and configuration
Private keys are not stored in the Docker image or Kubernetes YAML. Locally, they are supplied through `.env`, which is excluded by `.gitignore` and `.dockerignore`. In Kubernetes, the keys are supplied through a Kubernetes Secret named `campusconnect-secrets`. `SESSION_COOKIE_SECURE` is enabled in Kubernetes on the assumption that HTTPS is provided by an ingress or load balancer; it is disabled only for local HTTP testing.

## 7. Verification and evidence
The package includes commands for local Docker and Kubernetes verification in `DEVOPS_GUIDE.md`. Actual evidence should be captured after running the commands: successful image build, Compose status, non-root UID, GitHub Actions test result, Trivy scan, and Kubernetes resources. Do not claim GitHub Actions or Kubernetes succeeded until those steps have actually run in the user's environment.

## 8. Limitations
The login rate limiter is in-memory and not shared between replicas. SQLite is appropriate for this small coursework demonstration but not a horizontally scaled deployment. The CI workflow and Kubernetes deployment require a GitHub repository, a published image and a running Kubernetes cluster before they can be demonstrated.
