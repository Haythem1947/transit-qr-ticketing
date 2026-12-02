# Transit QR Ticketing

A small ticket app used to demonstrate Git, Docker, Jenkins and Kubernetes.

## Application (M1)

_To be completed._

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

_To be completed._

## Pipeline (M4)

_To be completed._

## Kubernetes (M5)

_To be completed._