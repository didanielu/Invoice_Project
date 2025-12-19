from __future__ import annotations

import aws_cdk as cdk
from aws_cdk import Stack, aws_wafv2 as wafv2
from constructs import Construct


class WafStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        env_name: str,
        rest_api_id: str,
        stage_name: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        web_acl = wafv2.CfnWebACL(
            self,
            "InvoiceWebAcl",
            default_action=wafv2.CfnWebACL.DefaultActionProperty(allow={}),
            scope="REGIONAL",
            name=f"InvoiceCodex-{env_name}-WebACL",
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name=f"InvoiceCodex{env_name}WebAcl",
                sampled_requests_enabled=True,
            ),
            rules=[
                self._managed_rule(
                    name="AWSCommonRules",
                    priority=0,
                    vendor="AWS",
                    managed_group="AWSManagedRulesCommonRuleSet",
                ),
                self._managed_rule(
                    name="AWSBadInputs",
                    priority=1,
                    vendor="AWS",
                    managed_group="AWSManagedRulesKnownBadInputsRuleSet",
                ),
                self._managed_rule(
                    name="AWSIpReputation",
                    priority=2,
                    vendor="AWS",
                    managed_group="AWSManagedRulesAmazonIpReputationList",
                ),
            ],
        )

        resource_arn = f"arn:aws:apigateway:{self.region}::/restapis/{rest_api_id}/stages/{stage_name}"

        wafv2.CfnWebACLAssociation(
            self,
            "ApiGatewayWafAssociation",
            resource_arn=resource_arn,
            web_acl_arn=web_acl.attr_arn,
        )

        cdk.CfnOutput(self, "WebAclArn", value=web_acl.attr_arn)

    def _managed_rule(
        self,
        *,
        name: str,
        priority: int,
        vendor: str,
        managed_group: str,
    ) -> wafv2.CfnWebACL.RuleProperty:
        return wafv2.CfnWebACL.RuleProperty(
            name=name,
            priority=priority,
            statement=wafv2.CfnWebACL.StatementProperty(
                managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                    vendor_name=vendor,
                    name=managed_group,
                )
            ),
            override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name=f"{name}Metrics",
                sampled_requests_enabled=True,
            ),
        )
