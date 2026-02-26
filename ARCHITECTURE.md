# Observability Architecture

This diagram visualizes the two-server architecture, depicting how the application telemetry is collected, forwarded, stored, and visualized.

```mermaid
flowchart TB
    %% Definitions
    subgraph Server 2 [Server 2 / App Node]
        direction TB
        App[Python Application<br/><i>:8000</i>]
        Alloy[Grafana Alloy<br/><i>Telemetry Collector Agent</i>]
        Docker_S2[(Docker Socket<br/>/var/run/docker.sock)]
    end

    subgraph Server 1 [Server 1 / Observability Stack]
        direction TB
        Grafana[Grafana UI<br/><i>:3000</i>]
        Prometheus[(Prometheus TSDB<br/><i>:9090</i>)]
        Loki[(Grafana Loki DB<br/><i>:3100</i>)]
        cAdvisor[cAdvisor<br/><i>Container Exporter</i>]
        Docker_S1[(Docker Socket)]
    end

    %% Server 2 Internals
    App -- /metrics --> Alloy
    App -. stdout logs .-> Docker_S2
    Docker_S2 -- Scrapes Logs --> Alloy

    %% Cross-Server Communication
    Alloy == Forwards Metrics ==> Prometheus
    Alloy == Forwards Logs ==> Loki

    %% Server 1 Internals
    Docker_S1 -- Scrapes Local Metrics --> cAdvisor
    cAdvisor -- Exposes /metrics --> Prometheus
    Prometheus -- PromQL Queries --- Grafana
    Loki -- LogQL Queries --- Grafana
    
    %% Styling
    classDef serverBox fill:#2a2e38,stroke:#5c6bc0,stroke-width:2px,color:#fff;
    classDef appBox fill:#4caf50,stroke:#388e3c,stroke-width:2px,color:#fff;
    classDef toolBox fill:#f57c00,stroke:#e65100,stroke-width:2px,color:#fff;
    classDef dbBox fill:#0288d1,stroke:#01579b,stroke-width:2px,color:#fff;
    classDef dockerBox fill:#263238,stroke:#00bcd4,stroke-width:2px,color:#fff;
    
    class Server 1,Server 2 serverBox;
    class App appBox;
    class Alloy,Grafana,cAdvisor toolBox;
    class Prometheus,Loki dbBox;
    class Docker_S1,Docker_S2 dockerBox;
```

## Component Breakdown

### Server 2 (App Node)
* **Python Application:** Exposes Prometheus counter/gauge metrics on `:8000/metrics` and writes logs directly to `stdout`.
* **Grafana Alloy:** Replaces the legacy Promtail/Agent tools. It is configured to scrape the local `localhost:8000/metrics` endpoint, mount the Docker socket to read all container logs, and push both data types across the network to Server 1.

### Server 1 (Observability Stack)
* **Prometheus:** The Time Series Database. It ingests metrics pushed from Alloy, and also runs local scrape jobs to collect metrics from itself and cAdvisor.
* **Loki:** The Log Aggregation System. It receives the stream of logs pushed from Alloy.
* **Grafana:** The Visualization layer. It connects natively to Prometheus and Loki, auto-provisioning the Dashboards and Alerting rules stored in this repository.
* **cAdvisor:** A daemon that attaches directly to the Docker socket/system roots to extract deep hardware resource metrics (CPU, Memory, Disk, Network) for every container running on Server 1.
