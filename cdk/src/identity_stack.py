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

        domain_prefix = (
            self.node.try_get_context("cognito_domain_prefix")
            or f"invoice-{env_name}".lower()
        )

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

        if domain_prefix:
            self.user_pool.add_domain(
                "UserPoolDomain",
                cognito_domain=cognito.CognitoDomainOptions(
                    domain_prefix=domain_prefix
                ),
            )

        google_id = self.node.try_get_context("google_client_id")
        google_secret = self.node.try_get_context("google_client_secret")
        google_provider: cognito.IUserPoolIdentityProvider | None = None
        if google_id and google_secret:
            google_provider = cognito.UserPoolIdentityProviderGoogle(
                self,
                "GoogleProvider",
                user_pool=self.user_pool,
                client_id=google_id,
                client_secret=google_secret,
                scopes=["profile", "email", "openid"],
                attribute_mapping=cognito.AttributeMapping(
                    email=cognito.ProviderAttribute.GOOGLE_EMAIL,
                    given_name=cognito.ProviderAttribute.GOOGLE_GIVEN_NAME,
                    family_name=cognito.ProviderAttribute.GOOGLE_FAMILY_NAME,
                ),
            )

        ms_id = self.node.try_get_context("microsoft_client_id")
        ms_secret = self.node.try_get_context("microsoft_client_secret")
        ms_tenant = self.node.try_get_context("microsoft_tenant_id") or "common"
        microsoft_provider: cognito.IUserPoolIdentityProvider | None = None
        if ms_id and ms_secret:
            issuer = f"https://login.microsoftonline.com/{ms_tenant}/v2.0"
            microsoft_provider = cognito.UserPoolIdentityProviderOidc(
                self,
                "MicrosoftProvider",
                user_pool=self.user_pool,
                client_id=ms_id,
                client_secret=ms_secret,
                issuer_url=issuer,
                attribute_request_method=cognito.OidcAttributeRequestMethod.GET,
                attribute_mapping=cognito.AttributeMapping(
                    email=cognito.ProviderAttribute.other("email"),
                    given_name=cognito.ProviderAttribute.other("given_name"),
                    family_name=cognito.ProviderAttribute.other("family_name"),
                ),
                scopes=["openid", "profile", "email"],
                endpoints=cognito.OidcEndpoints(
                    authorization=f"{issuer}/oauth2/v2.0/authorize",
                    token=f"{issuer}/oauth2/v2.0/token",
                    jwks_uri=f"{issuer}/discovery/v2.0/keys",
                    user_info=f"{issuer}/openid/userinfo",
                ),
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

        callback_urls = self.node.try_get_context("hostedui_callback_urls")
        logout_urls = self.node.try_get_context("hostedui_logout_urls")
        providers = [cognito.UserPoolClientIdentityProvider.COGNITO]
        if google_provider:
            providers.append(cognito.UserPoolClientIdentityProvider.GOOGLE)
        if microsoft_provider:
            providers.append(cognito.UserPoolClientIdentityProvider.custom("Microsoft"))

        if callback_urls:
            self.hosted_ui_client = self.user_pool.add_client(
                "HostedUiClient",
                o_auth=cognito.OAuthSettings(
                    flows=cognito.OAuthFlows(authorization_code_grant=True),
                    scopes=[
                        cognito.OAuthScope.OPENID,
                        cognito.OAuthScope.EMAIL,
                        cognito.OAuthScope.PROFILE,
                    ],
                    callback_urls=callback_urls,
                    logout_urls=logout_urls or callback_urls,
                ),
                supported_identity_providers=providers,
                generate_secret=False,
                prevent_user_existence_errors=True,
            )

        cdk.CfnOutput(self, "UserPoolId", value=self.user_pool.user_pool_id)
        cdk.CfnOutput(
            self, "UserPoolClientId", value=self.user_pool_client.user_pool_client_id
        )
