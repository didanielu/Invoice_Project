#!/usr/bin/env python3
import aws_cdk as cdk

from src.identity_stack import IdentityStack
from src.invoice_stack import InvoiceStack
from src.waf_stack import WafStack


app = cdk.App()
env_name = app.node.try_get_context("env") or "qa"

identity_stack = IdentityStack(app, "InvoiceIdentityStack", env_name=env_name)

api_stack = InvoiceStack(
    app,
    "InvoiceCodexStack",
    env_name=env_name,
    user_pool=identity_stack.user_pool,
    user_pool_client=identity_stack.user_pool_client,
)
api_stack.add_dependency(identity_stack)

WafStack(
    app,
    "InvoiceWafStack",
    env_name=env_name,
    rest_api_id=api_stack.rest_api.rest_api_id,
    stage_name=env_name,
).add_dependency(api_stack)

app.synth()
