# CampusConnect — Secure DevOps implementation

## Scope
This package applies the Secure DevOps topics covered in Weeks 1–7:
- Weeks 1–3: source control, safe repository practices and collaboration.
- Week 4: GitHub Actions CI pipeline.
- Week 5: Docker image build, `.dockerignore`, non-root runtime and Trivy image scanning.
- Week 6: Docker Compose, least privilege, restricted port publishing, read-only filesystem and dropped capabilities.
- Week 7: Kubernetes Deployment, Service, health probes, resource limits and pod security context.

## Before running locally
1. Copy `.env.example` to `.env`.
2. Put real local `SECRET_KEY` and `FERNET_KEY` values in `.env`. Never commit `.env`.
3. Ensure Docker Desktop is running.

## Docker
Build:
```powershell
docker build -t campusconnect:local .
```
Run with Compose:
```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f campusconnect
```
Open `http://127.0.0.1:5000`. Stop:
```powershell
docker compose down
```
The named volume keeps the SQLite database. To delete local data too:
```powershell
docker compose down -v
```

## GitHub Actions
1. Create a **private** GitHub repository.
2. Before pushing, check that `.env` is ignored:
```powershell
git status --short
```
3. Commit and push the project to the `main` branch.
4. Open the repository's **Actions** tab. The workflow runs pytest, builds the image and scans it with Trivy.
5. On a push to `main`, it also publishes the image to GHCR using the built-in `GITHUB_TOKEN`.
6. If GitHub blocks package publishing, enable Actions read/write package permissions in repository settings.

## Kubernetes
Kubernetes is optional until Docker Desktop Kubernetes is enabled and ready. The manifests assume an image is available at GHCR and a secret named `campusconnect-secrets` exists.

Create the secret from your own local values (do not paste keys into chat or commit them):
```powershell
kubectl create secret generic campusconnect-secrets --from-literal=secret-key='YOUR_LOCAL_SECRET_KEY' --from-literal=fernet-key='YOUR_LOCAL_FERNET_KEY'
```
Edit `k8s/deployment.yaml` and replace `YOUR_GITHUB_USERNAME` with your GitHub username.
Apply:
```powershell
kubectl apply -f k8s/
kubectl get deployments,pods,services,pvc
kubectl port-forward service/campusconnect 8080:80
```
Open `http://127.0.0.1:8080`. Remove:
```powershell
kubectl delete -f k8s/
kubectl delete secret campusconnect-secrets
```

## Important architecture decision: one Kubernetes replica
The app currently uses SQLite, a local file database. Two independent Pods with local SQLite files would not share registrations, and mounting one SQLite file into multiple writers can cause locking and data-integrity problems. Therefore this manifest uses **one replica** for correctness. To scale to two or more replicas, migrate to a managed/shared database such as PostgreSQL and configure a shared rate-limit store. Do not claim multi-replica support with the current SQLite design.

## Security controls
- `.dockerignore` excludes `.env`, database files, logs, evidence and caches from the build context.
- The image runs as UID 10001, not root.
- Compose publishes only to `127.0.0.1`, uses a read-only root filesystem, drops all Linux capabilities and enables `no-new-privileges`.
- Kubernetes uses non-root UID, RuntimeDefault seccomp, read-only root filesystem, dropped capabilities, no service-account token, probes and resource limits.
- Secrets are supplied at runtime through environment configuration / Kubernetes Secret, not copied into the image.
- GitHub Actions runs tests before image build/scan and publishes only after the previous jobs succeed.

## Limitations
- The rate limiter is in-memory and is not shared across replicas.
- SQLite is suitable for this small local coursework app, not horizontally scaled production use.
- `SESSION_COOKIE_SECURE=true` is set in Kubernetes and assumes HTTPS is terminated by an ingress or load balancer. Local Compose uses HTTP and sets it false.
- Trivy may report vulnerabilities in upstream packages; update the base image/dependencies and rerun the scan.
- The GitHub Actions workflow has not run until the repository is pushed to GitHub. Keep screenshots of actual successful runs only.

## Evidence to capture
1. `docker build` completes successfully.
2. `docker compose ps` shows the app running.
3. Browser shows CampusConnect at localhost.
4. `docker compose exec campusconnect id` shows UID 10001 (non-root).
5. GitHub Actions run shows pytest passing.
6. Trivy scan result.
7. `kubectl get deployments,pods,services,pvc` shows the Kubernetes resources.
8. `kubectl describe deployment campusconnect` shows security context and probes.
