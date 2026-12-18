# Transit QR Ticketing

A small ticket app used to demonstrate Git, Docker, Jenkins and Kubernetes.

## Team

| Member | Name                  | Responsibilities                                                                                                                             |
| ------ | --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| M1     | BENNAMANE Haythem     | GitHub repository (protected `main`, templates, `.gitignore`), ticket-service and validation-service code, web pages (passenger and gate), automatic tests, live-change demo |
| M2     | ZEMOURENE Zineddine   | Database: MySQL, SQLAlchemy layer (`db.py`, `models.py`), MySQL in Kubernetes (`20-mysql.yaml`), persistence, backup/restore                 |
| M3     | DACI Mohamed abdelhak | Dockerfiles, `.dockerignore`, `docker-compose.yml`, Docker Hub repositories                                                                  |
| M4     | LARIBI Abderaouf      | Jenkins on the CI host, `Jenkinsfile` (6 stages), credentials, `scripts/smoke.sh`, failing-test demo                                         |
| M5     | AYOUZ Yanis           | Minikube cluster, namespace, ConfigMap, Secret, service manifests, kubeconfig for Jenkins, scaling/self-healing/rollback demos               |

## Technologies

| Technology                              | Used for                                                          |
| --------------------------------------- | ----------------------------------------------------------------- |
| Python 3.12, FastAPI, Uvicorn, Pydantic | The two web services and their Swagger pages (`/docs`)            |
| SQLAlchemy + PyMySQL                    | Database access from Python                                       |
| MySQL 8.0                               | Permanent storage of tickets                                      |
| qrcode, httpx                           | QR pictures; call from validation-service to ticket-service       |
| pytest, flake8                          | Automatic tests; code style                                       |
| Git, GitHub                             | Branches, pull requests with review, protected `main`             |
| Docker, Docker Compose                  | Images of the services; local deployment of MySQL + both services |
| Docker Hub                              | Published images, tagged `1.0.<build number>`                     |
| Jenkins                                 | CI/CD pipeline: test, build, push, deploy, verify                 |
| Kubernetes (Minikube), kubectl          | Deployment, scaling, self-healing, rollback                       |

## Architecture

```mermaid
flowchart LR
    GH[GitHub<br/>main protected, PRs] -->|poll every 2 min| J[Jenkins<br/>Test, Build, Push, Deploy, Verify]
    J -->|push 1.0.build| DH[(Docker Hub<br/>boodaci/transit-*)]
    J -->|kubectl apply| K8S
    subgraph K8S[Kubernetes - namespace transit]
        V[validation-service<br/>1 pod, NodePort 30081] -->|POST /tickets/code/use| T[ticket-service<br/>2 pods, NodePort 30080]
        T -->|SQL| M[(MySQL 8.0<br/>PVC mysql-pvc 1Gi)]
    end
    U([Passenger]) -->|create ticket, QR| T
    G([Station gate]) -->|scan code| V
```

- **ticket-service** owns the data: it creates tickets, stores them in MySQL, draws the QR code and marks a ticket as used (only once).
- **validation-service** is the gate: it asks ticket-service to use the scanned ticket and answers `VALID`, `ALREADY_USED` or `NOT_FOUND`.
- Settings come from the ConfigMap `transit-config`, passwords from the Secret `transit-secret` (not in Git). MySQL keeps its data on the PersistentVolumeClaim `mysql-pvc`.
- After every merge into `main`, Jenkins tests, builds, pushes the images to Docker Hub and deploys them to Kubernetes.

## Docker images (registry)

| Image                                | Link                                                        |
| ------------------------------------ | ----------------------------------------------------------- |
| `boodaci/transit-ticket-service`     | https://hub.docker.com/r/boodaci/transit-ticket-service     |
| `boodaci/transit-validation-service` | https://hub.docker.com/r/boodaci/transit-validation-service |

Each Jenkins build pushes both images with the tag `1.0.<build number>`. Example:

```bash
docker pull boodaci/transit-validation-service:1.0.4
```

## Application (M1)

The app has **two small services** written in Python (FastAPI). They talk to each other over HTTP.

- **ticket-service** (port 8000): creates tickets, stores them in MySQL, shows a QR code for each ticket, and marks a ticket as used (a ticket can be used only once).
- **validation-service** (port 8001): the "gate scanner". It receives a scanned code and asks ticket-service to use the ticket. It answers `VALID`, `ALREADY_USED` or `NOT_FOUND`.

| Endpoint                   | Service            | What it does                  |
| -------------------------- | ------------------ | ----------------------------- |
| `GET /`                    | both               | web page (passenger / gate)   |
| `POST /tickets`            | ticket-service     | create a ticket               |
| `GET /tickets/{code}`      | ticket-service     | read a ticket                 |
| `GET /tickets/{code}/qr`   | ticket-service     | QR picture of the ticket      |
| `POST /tickets/{code}/use` | ticket-service     | use the ticket (only once)    |
| `POST /validate`           | validation-service | the gate scans a code         |
| `GET /health`              | both               | "I am alive" + version number |

**Try it:** start everything with `docker compose up --build -d`, then open the web pages http://localhost:8000/ (passenger) and http://localhost:8001/ (gate), or the API pages http://localhost:8000/docs and http://localhost:8001/docs.

Example: create a ticket with
`{"passenger_name":"Amine","origin":"Central","destination":"Airport"}`, copy the `code`, then send `{"code":"<the code>"}` to `POST /validate`: first `VALID`, then `ALREADY_USED`.

**Tests:** `python -m pytest -v` inside each service folder (13 tests: 7 + 6). The tests use a temporary in-memory database, so they never touch the real MySQL.

### Web interface

- **Passenger page** http://localhost:8000/ (Kubernetes: port 30080): get a ticket, see it as a pass with its QR code, copy the code, save the QR code, print the ticket or save it as PDF.
- **Gate page** http://localhost:8001/ (Kubernetes: port 30081): read a ticket with the camera, from a photo, or by its code. Results: Valid, Already used, Not found.
- The camera works only on `https` or `localhost` (browser rule). Photo and Code work everywhere.
- QR codes are read with jsQR (Apache 2.0), served by validation-service from `app/static/jsQR.js`, so the gate works without internet.

![Passenger page](docs/report/img/m1-ui-ticket.png)

![Gate page](docs/report/img/m1-ui-gate-valid.png)

## Database (M2)

**Technology:** MySQL 8.0

**Table:** `tickets`

Columns:

- `id` (Primary Key, auto-increment)
- `code` (Unique UUID for each ticket)
- `passenger_name` (VARCHAR 100)
- `origin` (VARCHAR 100)
- `destination` (VARCHAR 100)
- `status` (VARCHAR 20, default: "ISSUED")
- `created_at` (DATETIME, auto-generated)

### Configuration

**Passwords and secrets are NEVER committed to Git.**

- **Local development (Docker Compose):** Passwords are in the `.env` file (ignored by Git)
- **Kubernetes:** Passwords are in the `transit-secret` Secret (created by M5 on the cluster)
- **`.env.example`:** Contains only fake example values for reference

**Warning:** `docker compose down -v` will DELETE all data (removes the volume). Only use `-v` when you want to start with an empty database.

### Backup and Restore

> Replace `change_me_root` with the root password from your `.env` file.

**Create a backup:**

```bash
docker compose exec mysql sh -c "mysqldump -uroot -pchange_me_root transit > /tmp/backup.sql"
docker compose cp mysql:/tmp/backup.sql backup.sql
```

**Restore from backup:**

```bash
docker compose cp backup.sql mysql:/tmp/backup.sql
docker compose exec mysql sh -c "mysql -uroot -pchange_me_root transit < /tmp/backup.sql"
```

### Data Persistence

Data survives container restarts because it's stored on a Docker volume (`mysqldata` in Docker Compose) or a PersistentVolumeClaim (`mysql-pvc` in Kubernetes).

## How to run (M3)

This section explains how to build and run the Ticket Service and Validation Service using Docker Compose.

### Prerequisites

- Docker Desktop installed and running.
- Git installed.
- Access to this GitHub repository.

### Clone the repository

```bash
git clone https://github.com/Haythem1947/transit-qr-ticketing.git
cd transit-qr-ticketing
```

### Configure environment variables

Create the `.env` file from the example:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

Configure the required MySQL environment variables in `.env`.

Do not commit `.env` or expose database passwords and secrets.

### Build and start the services

Run the following command:

```bash
docker compose up --build -d
```

This command builds the Docker images and starts the application containers in detached mode.

### Check container status

```bash
docker compose ps
```

The MySQL container should become healthy, and the Ticket and Validation services should be running.

### Access the services

| Service                    | URL                          |
| -------------------------- | ---------------------------- |
| Passenger page (web)       | http://localhost:8000/       |
| Gate page (web)            | http://localhost:8001/       |
| Ticket Service Swagger     | http://localhost:8000/docs   |
| Validation Service Swagger | http://localhost:8001/docs   |
| Ticket Service Health      | http://localhost:8000/health |
| Validation Service Health  | http://localhost:8001/health |

### Run smoke tests

If the smoke test script is available:

```bash
bash scripts/smoke.sh http://localhost:8000 http://localhost:8001
```

The tests verify service health, ticket creation, and ticket validation.

### Stop the application

Stop the containers:

```bash
docker compose down
```

To also delete the database volume and its data:

```bash
docker compose down -v
```

**Warning:** `docker compose down -v` deletes the database volume. Use it only when you intentionally want to remove the stored data.

## Pipeline (M4)

Jenkins runs the `Jenkinsfile` with 6 stages:

1. **Checkout**: gets the source code from GitHub.
2. **Test**: runs pytest for ticket-service and validation-service; if a test fails, the pipeline stops.
3. **Build Images**: builds the two Docker images, tagged `1.0.<build number>`.
4. **Push Images**: logs in to Docker Hub and pushes both tagged images.
5. **Deploy**: puts the Docker Hub user and the version tag into `k8s/*.yaml`, runs `kubectl apply` and waits for the rollouts.
6. **Verify**: checks `/health` of both services in Kubernetes and runs `scripts/smoke.sh`.

**Starts by itself:** Jenkins checks GitHub every 2 minutes (`pollSCM`); a merge into `main` starts a build.

**Credentials** (names only, values are never in Git):

- `dockerhub-creds`: Docker Hub username and token
- `kubeconfig-ci`: kubeconfig file for the cluster

**Failed-test demo:** a deliberately failing test turned the Test stage red (build #7), the next stages were skipped and nothing was deployed. The build is kept in Jenkins. A revert PR restored a green pipeline.

**Rollback:**

```bash
kubectl -n transit rollout history deployment/ticket-service
kubectl -n transit rollout undo deployment/ticket-service --to-revision=<N>
kubectl -n transit rollout status deployment/ticket-service
kubectl -n transit get deploy ticket-service -o wide
```

Choose a revision whose image tag was really pushed to Docker Hub.

## Kubernetes (M5)

The application runs on a local Minikube cluster in the namespace `transit`. All manifests are in the `k8s/` folder.

### Files in `k8s/`

| File                         | What it is                                                                                                 |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `00-namespace.yaml`          | Creates the `transit` namespace                                                                            |
| `10-configmap.yaml`          | `transit-config` ConfigMap with non-sensitive settings (MySQL host, port and database, ticket service URL) |
| `20-mysql.yaml`              | MySQL Deployment, ClusterIP Service and a 1Gi PersistentVolumeClaim (`mysql-pvc`)                          |
| `30-ticket-service.yaml`     | ticket-service Deployment (2 replicas) and NodePort Service on port 30080                                  |
| `40-validation-service.yaml` | validation-service Deployment and NodePort Service on port 30081                                           |

The Secret `transit-secret` (MySQL user, password and root password) is created by hand on the cluster and is **not** stored in Git. The image names use the placeholders `DOCKERHUB_USER` and `IMAGE_TAG`, which Jenkins replaces before `kubectl apply`.

### Ports

| Port  | Use                                 |
| ----- | ----------------------------------- |
| 30080 | ticket-service (passenger page at `/`, Swagger at `/docs`) |
| 30081 | validation-service (gate page at `/`, `/health`)           |
| 3306  | MySQL (inside the cluster only)     |

The NodePorts are published on `127.0.0.1` of the CI host. From another computer, use an SSH tunnel:

```bash
ssh -L 8000:127.0.0.1:30080 -L 8001:127.0.0.1:30081 <user>@<CI host address>
```

Then open `http://localhost:8000/` (passenger page), `http://localhost:8001/` (gate page, the camera works here because it is `localhost`), `http://localhost:8000/docs` and `http://localhost:8001/health`.

### Demo commands

```bash
# 1. Scaling
kubectl -n transit scale deployment/ticket-service --replicas=4
kubectl -n transit get pods -w
kubectl -n transit scale deployment/ticket-service --replicas=2

# 2. Self-repair
kubectl -n transit get pods
kubectl -n transit delete pod <ticket-service pod name>
kubectl -n transit get pods

# 3. Logs and resources
kubectl -n transit logs deploy/ticket-service --tail=20
kubectl -n transit describe pod <pod name>
kubectl top pods -n transit

# 4. Rollback
kubectl -n transit rollout history deployment/ticket-service
kubectl -n transit rollout undo deployment/ticket-service
kubectl -n transit rollout status deployment/ticket-service
```

### Restart after a reboot

Jenkins and Tailscale start by themselves. Minikube does not:

```bash
minikube start --driver=docker --memory=4096 --cpus=2 --ports=30080:30080 --ports=30081:30081
kubectl -n transit get pods
bash scripts/smoke.sh http://127.0.0.1:30080 http://127.0.0.1:30081
```

All pods must be `Running` and the smoke test must end with `SMOKE OK`. Data is kept, because MySQL uses a PersistentVolumeClaim.
