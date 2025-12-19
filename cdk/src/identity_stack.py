from __future__ import annotations

import aws_cdk as cdk
from aws_cdk import RemovalPolicy, Stack, aws_cognito as cognito
from constructs import Construct


class IdentityStack(Stack):
    """Stack dedicated to Cognito resources so they can be reused by other stacks."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        env_name: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        removal_policy = (
            RemovalPolicy.DESTROY if env_name != "prd" else RemovalPolicy.RETAIN
        )

        security_mode = (
            (self.node.try_get_context("cognito_security_mode") or "OFF")
            .strip()
            .upper()
        )
        security_mode_enum = {
            "OFF": cognito.AdvancedSecurityMode.OFF,
            "AUDIT": cognito.AdvancedSecurityMode.AUDIT,
            "ENFORCED": cognito.AdvancedSecurityMode.ENFORCED,
        }.get(security_mode, cognito.AdvancedSecurityMode.OFF)

        self.user_pool = cognito.UserPool(
            self,
            "InvoiceUserPool",
            user_pool_name=f"InvoiceCodex-{env_name}",
            self_sign_up_enabled=False,
            sign_in_aliases=cognito.SignInAliases(username=True, email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            removal_policy=removal_policy,
            advanced_security_mode=security_mode_enum,
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=True),
                family_name=cognito.StandardAttribute(required=True, mutable=True),
                given_name=cognito.StandardAttribute(required=True, mutable=True),
            ),
            user_verification=cognito.UserVerificationConfig(
                email_subject="Confirma tu cuenta de InvoiceCodex",
                email_style=cognito.VerificationEmailStyle.CODE,
            ),
            password_policy=cognito.PasswordPolicy(
                min_length=10,
                require_digits=True,
                require_lowercase=True,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            email=cognito.UserPoolEmail.with_cognito(),
        )

        self.user_pool_client = self.user_pool.add_client(
            "InvoiceUserPoolClient",
            auth_flows=cognito.AuthFlow(
                admin_user_password=True,
                user_password=True,
                user_srp=True,
            ),
            generate_secret=False,
            prevent_user_existence_errors=True,
        )

        cdk.CfnOutput(self, "UserPoolId", value=self.user_pool.user_pool_id)
        cdk.CfnOutput(
            self, "UserPoolClientId", value=self.user_pool_client.user_pool_client_id
        )
