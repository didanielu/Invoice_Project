#!/usr/bin/env python3
import aws_cdk as cdk

from src.invoice_stack import InvoiceStack


app = cdk.App()
env_name = app.node.try_get_context("env") or "qa"

InvoiceStack(app, "InvoiceCodexStack", env_name=env_name)

app.synth()
