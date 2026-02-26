import time
import logging
import random
from prometheus_client import start_http_server, Counter, Gauge

# Configure raw python logging (simulating app output)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("python-app")

# Prometheus Metrics
REQUEST_COUNT = Counter('app_requests_total', 'Total app requests')
IN_PROGRESS = Gauge('app_requests_in_progress', 'Requests currently in progress')

def process_request():
    with IN_PROGRESS.track_inprogress():
        REQUEST_COUNT.inc()
        # Randomly throw an error 20% of the time so the dashboards have something to show
        if random.random() < 0.2:
            logger.error("Failed to process request - simulated database connection timeout")
        else:
            logger.info("Processed a request - emitting metrics to Prometheus client")
        time.sleep(1)

if __name__ == '__main__':
    # Start up the server to expose the metrics.
    # Alloy will scrape this on port 8000/metrics
    start_http_server(8000)
    logger.info("Python application started. Generating logs and metrics on port 8000.")
    while True:
        process_request()
