from __future__ import annotations

import os

from aws_lambda_powertools import Logger, Metrics, Tracer

SERVICE_NAME = os.getenv("POWERTOOLS_SERVICE_NAME", "invoice-api")
METRICS_NAMESPACE = os.getenv("POWERTOOLS_METRICS_NAMESPACE", "InvoiceCodex")

logger = Logger(service=SERVICE_NAME)
tracer = Tracer(service=SERVICE_NAME)
metrics = Metrics(namespace=METRICS_NAMESPACE)
