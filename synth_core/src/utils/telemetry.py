import logging
import time
from pythonjsonlogger import jsonlogger
from contextlib import contextmanager
from src.config.settings import settings

def setup_logging():
    logger = logging.getLogger()
    logHandler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        '%(asctime)s %(name)s %(levelname)s %(message)s %(job_id)s'
    )
    logHandler.setFormatter(formatter)
    logger.addHandler(logHandler)
    logger.setLevel(logging.INFO if settings.ENV == "prod" else logging.DEBUG)
    return logging.getLogger(settings.SERVICE_NAME)

logger = setup_logging()

class MetricsTracker:
    """
    Placeholder for Prometheus metrics. 
    In Phase 5, this will push to a PushGateway.
    """
    @staticmethod
    def record_latency(component: str, duration_ms: float):
        # In production: PROMETHEUS_LATENCY.labels(component).observe(duration_ms)
        logger.debug("metric_latency", extra={"component": component, "ms": duration_ms})

    @staticmethod
    def increment_counter(metric: str, status: str):
        # In production: PROMETHEUS_COUNTER.labels(metric, status).inc()
        pass

@contextmanager
def measure_time(component_name: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        duration = (time.perf_counter() - start) * 1000
        MetricsTracker.record_latency(component_name, duration)