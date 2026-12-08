# Transit QR Ticketing

A small ticket app used to demonstrate Git, Docker, Jenkins and Kubernetes.

## Application (M1)

The app has **two small services** written in Python (FastAPI). They talk to each other over HTTP.

- **ticket-service** (port 8000): creates tickets, stores them in MySQL, shows a QR code for each ticket, and marks a ticket as used (a ticket can be used only once).
- **validation-service** (port 8001): the "gate scanner". It receives a scanned code and asks ticket-service to use the ticket. It answers `VALID`, `ALREADY_USED` or `NOT_FOUND`.

| Endpoint                   | Service            | What it does                  |
| -------------------------- | ------------------ | ----------------------------- |
| `POST /tickets`            | ticket-service     | create a ticket               |
| `GET /tickets/{code}`      | ticket-service     | read a ticket                 |
| `GET /tickets/{code}/qr`   | ticket-service     | QR picture of the ticket      |
| `POST /tickets/{code}/use` | ticket-service     | use the ticket (only once)    |
| `POST /validate`           | validation-service | the gate scans a code         |
| `GET /health`              | both               | "I am alive" + version number |

**Try it:** start everything with `docker compose up --build -d`, then open http://localhost:8000/docs and http://localhost:8001/docs.

Example: create a ticket with
`{"passenger_name":"Amine","origin":"Central","destination":"Airport"}`, copy the `code`, then send `{"code":"<the code>"}` to `POST /validate`: first `VALID`, then `ALREADY_USED`.

**Tests:** `python -m pytest -v` inside each service folder. The tests use a temporary in-memory database, so they never touch the real MySQL.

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

| Service | URL |
|---|---|
| Ticket Service Swagger | http://localhost:8000/docs |
| Validation Service Swagger | http://localhost:8001/docs |
| Ticket Service Health | http://localhost:8000/health |
| Validation Service Health | http://localhost:8001/health |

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

_To be completed._
