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

On Windows PowerShell:
```powershell
Copy-Item .env.example .env
```

Configure the required database variables in `.env`.

### Start the application
```bash
docker compose up --build -d
```

### Access the services
- Ticket Service Swagger: http://localhost:8000/docs
- Validation Service Swagger: http://localhost:8001/docs
- Ticket Service Health: http://localhost:8000/health
- Validation Service Health: http://localhost:8001/health

### Check containers
```bash
docker compose ps
```

### Stop the application
```bash
docker compose down
```

To stop and delete the database volume:
```bash
docker compose down -v
```


## Pipeline (M4)

_To be completed._

## Kubernetes (M5)

_To be completed._
