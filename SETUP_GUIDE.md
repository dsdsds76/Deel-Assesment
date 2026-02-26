# Observability Stack Setup Guide

This guide details how to deploy the observability architecture across **two separate servers** (physical or virtual).

## Architecture Overview

* **Server 1 (Observability Stack):** Acts as the centralized monitoring hub. It runs Prometheus (metrics), Loki (logs), Grafana (visualization), and cAdvisor (local container metrics).
* **Server 2 (Application Stack):** Hosts your workload (e.g., Python application) and Grafana Alloy. Alloy runs as a local agent, scraping telemetry from the app and Docker, then shipping it securely to Server 1.

## Prerequisites

1. Two Linux servers with **Docker** and **Docker Compose** installed.
2. Network connectivity between the two servers.
   - **Server 1** must allow incoming traffic on ports `3000` (Grafana), `9090` (Prometheus), and `3100` (Loki).

---

## Deployment: Server 1 (Observability Stack)

Server 1 will host the core databases and the Grafana UI.

### 1. File Structure
Copy the following files and directories from this repository to Server 1:
- `docker-compose.yml` (We will modify this below)
- `prometheus/` (Configuration for Prometheus)
- `loki/` (Configuration for Loki)
- `grafana/` (Auto-provisioned Dashboards, Alerts, and Datasources)

### 2. Configure Docker Compose
Create a `docker-compose.yml` on Server 1 specifically for the observability components:

```yaml
services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus-node
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--enable-feature=remote-write-receiver'
    ports:
      - "9090:9090"
    restart: unless-stopped

  loki:
    image: grafana/loki:latest
    container_name: loki-node
    user: root
    volumes:
      - ./loki/local-config.yaml:/etc/loki/local-config.yaml
      - loki_data:/loki
    command: -config.file=/etc/loki/local-config.yaml
    ports:
      - "3100:3100"
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: grafana-node
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning/datasources:/etc/grafana/provisioning/datasources
      - ./grafana/provisioning/dashboards:/etc/grafana/provisioning/dashboards
      - ./grafana/provisioning/alerting:/etc/grafana/provisioning/alerting
      - ./grafana/dashboards:/var/lib/grafana/dashboards
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    ports:
      - "3000:3000"
    depends_on:
      - prometheus
      - loki
    restart: unless-stopped

  cadvisor:
    image: gcr.io/cadvisor/cadvisor:v0.49.1
    container_name: cadvisor-node
    privileged: true
    volumes:
      - /:/rootfs:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - /sys:/sys:ro
      - /var/lib/docker:/var/lib/docker:ro
      - /dev/disk:/dev/disk:ro
    ports:
      - "8080:8080"
    restart: unless-stopped

volumes:
  grafana_data:
  loki_data:
```

### 3. Start Server 1
Boot up the observability stack:
```bash
docker compose up -d
```

---

## Deployment: Server 2 (Application Stack)

Server 2 runs your actual application alongside the Grafana Alloy forwarder.

### 1. File Structure
Copy the following files from this repository to Server 2:
- `app/` (Contains the Python app and its Dockerfile)
- `alloy/` (Contains the Alloy `config.river` file)

### 2. Configure Grafana Alloy (Important!)
Because Server 2 is no longer on the same local Docker network as Server 1, Alloy needs to know the **public or private IP Address of Server 1** so it can forward the telemetry.

Open `alloy/config.river` and modify the remote endpoints at the bottom of the file:

```river
// Replace <SERVER_1_IP> with the actual IP address or hostname of Server 1.

prometheus.remote_write "default" {
  endpoint {
    url = "http://<SERVER_1_IP>:9090/api/v1/write"
  }
}

loki.write "default" {
  endpoint {
    url = "http://<SERVER_1_IP>:3100/loki/api/v1/push"
  }
}
```

### 3. Configure Docker Compose
Create a `docker-compose.yml` on Server 2 for the application components:

```yaml
services:
  python-app:
    build: ./app
    container_name: python-app-node
    ports:
      - "8000:8000"
    restart: unless-stopped

  alloy:
    image: grafana/alloy:latest
    container_name: alloy-node
    volumes:
      - ./alloy/config.river:/etc/alloy/config.river:ro
      # Mount the Docker socket so Alloy can read container logs natively
      - /var/run/docker.sock:/var/run/docker.sock:ro
    command:
      - run
      - --server.http.listen-addr=0.0.0.0:12345
      - /etc/alloy/config.river
    ports:
      - "12345:12345"
    depends_on:
      - python-app
    restart: unless-stopped
```

### 4. Start Server 2
Boot up the application stack:
```bash
docker compose up -d --build
```

---

## Verification & Usage

1. **Access Grafana:** Open a browser and navigate to `http://<SERVER_1_IP>:3000` (Login: `admin` / `admin`).
2. **Review Auto-Provisioned Dashboards:**
   - **Dashboard 1 (Application Metrics & Logs):** Surfacing the filtered `ERROR` logs and usage metrics routed from Server 2's Python App.
   - **Dashboard 2 (Infrastructure Logs):** Surfacing the container CPU, Memory, Uptime, and communication statuses of both physical servers and all their running containers.
3. **Review Alerting:** Navigate to the Alerting section in the Grafana sidebar. You will find your 6 IaC-provisioned alerts mapped to `alerts@alerts.com` (High CPU, High Memory, Low Disk, App Error Anomaly, Alloy Comm Drop, Server Down).
