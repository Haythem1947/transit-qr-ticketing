# M3 — Docker Deployment Guide

## 1. Prerequisites

- Docker Desktop installed and running.
- Git installed.
- Access to the Transit QR Ticketing repository.

## 2. Clone the repository

```bash
git clone https://github.com/Haythem1947/transit-qr-ticketing.git
cd transit-qr-ticketing
```

## 3. Configure environment variables

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required database variables in `.env`.

## 4. Build and start the services

```bash
docker compose up --build -d
```

## 5. Verify containers

```bash
docker compose ps
```

The following containers should be running:
- MySQL
- Ticket Service
- Validation Service

## 6. Access the APIs

- Ticket Service: http://localhost:8000/docs
- Validation Service: http://localhost:8001/docs

## 7. Stop the services

```bash
docker compose down
```

To stop the services and delete the database volume:

```bash
docker compose down -v
```

## 8. Docker Hub images

- `boodaci/transit-ticket-service:0.0.1`
- `boodaci/transit-validation-service:0.0.1`

## 9. M3 contribution

M3 implemented Dockerfiles for both services, configured Docker Compose networking and persistent MySQL storage, published the container images to Docker Hub, and tested the downloaded validation image.