from __future__ import annotations

from pathlib import Path

import aws_cdk as cdk
from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigateway,
    aws_cognito as cognito,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_lambda_python_alpha as lambda_python,
    aws_logs as logs,
)
from constructs import Construct


class InvoiceStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        env_name: str,
        user_pool: cognito.UserPool,
        user_pool_client: cognito.UserPoolClient,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        project_root = Path(__file__).resolve().parents[2]
        backend_path = project_root / "backend"
        ttl_by_env = {"prd": 24}
        default_ttl = ttl_by_env.get(env_name, 1)
        idempotency_ttl_hours = int(
            self.node.try_get_context("idempotency_ttl_hours") or default_ttl
        )
        idempotency_ttl_seconds = idempotency_ttl_hours * 3600
        idempotency_hmac_secret = (
            self.node.try_get_context("idempotency_hmac_secret")
            or "idempotency_hmac_secret"
        )
        max_login_attempts = int(
            self.node.try_get_context("auth_max_login_attempts") or 3
        )

        company_table = self._create_table(
            "CompanyTable",
            table_name=f"Company-{env_name}",
            partition_key=("CompanyId", dynamodb.AttributeType.STRING),
        )

        user_table = self._create_table(
            "UserTable",
            table_name=f"User-{env_name}",
            partition_key=("UserId", dynamodb.AttributeType.STRING),
        )

        company_user_table = self._create_table(
            "CompanyUserTable",
            table_name=f"CompanyUser-{env_name}",
            partition_key=("CompanyId", dynamodb.AttributeType.STRING),
            sort_key=("UserId", dynamodb.AttributeType.STRING),
        )

        company_user_table.add_global_secondary_index(
            index_name="GSI1",
            partition_key=dynamodb.Attribute(
                name="UserId", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="CompanyId", type=dynamodb.AttributeType.STRING
            ),
        )

        feature_flags_table = self._create_table(
            "FeatureFlagsTable",
            table_name=f"FeatureFlags-{env_name}",
            partition_key=("flag", dynamodb.AttributeType.STRING),
        )

        idempotency_table = self._create_table(
            "IdempotencyTable",
            table_name=f"Idempotency-{env_name}",
            partition_key=("id", dynamodb.AttributeType.STRING),
            time_to_live_attribute="expiration",
        )

        auth_attempts_table = self._create_table(
            "AuthAttemptsTable",
            table_name=f"AuthAttempts-{env_name}",
            partition_key=("Username", dynamodb.AttributeType.STRING),
        )

        runtime_config_table = self._create_table(
            "RuntimeConfigTable",
            table_name=f"RuntimeConfig-{env_name}",
            partition_key=("key", dynamodb.AttributeType.STRING),
        )

        lambda_environment = {
            "ENV_NAME": env_name,
            "COMPANY_TABLE_NAME": company_table.table_name,
            "USER_TABLE_NAME": user_table.table_name,
            "COMPANY_USER_TABLE_NAME": company_user_table.table_name,
            "FEATURE_FLAGS_TABLE_NAME": feature_flags_table.table_name,
            "FEATURE_FLAGS_TENANT_CLAIM": "custom:company_id",
            "FEATURE_FLAGS_PLAN_CLAIM": "custom:plan_id",
            "FEATURE_FLAGS_TENANT_HEADER": "x-company-id",
            "FEATURE_FLAGS_PLAN_HEADER": "x-plan-id",
            "IDEMPOTENCY_TABLE_NAME": idempotency_table.table_name,
            "IDEMPOTENCY_HMAC_SECRET": idempotency_hmac_secret,
            "AUTH_ATTEMPTS_TABLE_NAME": auth_attempts_table.table_name,
            "AUTH_MAX_LOGIN_ATTEMPTS": str(max_login_attempts),
            "RUNTIME_CONFIG_TABLE_NAME": runtime_config_table.table_name,
            "COGNITO_USER_POOL_ID": user_pool.user_pool_id,
            "COGNITO_USER_POOL_CLIENT_ID": user_pool_client.user_pool_client_id,
            "POWERTOOLS_METRICS_NAMESPACE": "InvoiceCodex",
            "POWERTOOLS_IDEMPOTENCY_EXPIRES_AFTER_SECONDS": str(
                idempotency_ttl_seconds
            ),
        }

        company_lambda = self._create_lambda(
            "CompanyApiLambda",
            entry=str(backend_path),
            index="src/company_lambda.py",
            function_name=f"CompanyApi-{env_name}",
            environment={
                **lambda_environment,
                "POWERTOOLS_SERVICE_NAME": "company-api",
            },
        )

        user_lambda = self._create_lambda(
            "UserApiLambda",
            entry=str(backend_path),
            index="src/user_lambda.py",
            function_name=f"UserApi-{env_name}",
            environment={**lambda_environment, "POWERTOOLS_SERVICE_NAME": "user-api"},
        )

        auth_lambda = self._create_lambda(
            "AuthApiLambda",
            entry=str(backend_path),
            index="src/auth_lambda.py",
            function_name=f"AuthApi-{env_name}",
            environment={**lambda_environment, "POWERTOOLS_SERVICE_NAME": "auth-api"},
            memory_size=256,
            timeout=Duration.seconds(15),
        )

        health_lambda = self._create_lambda(
            "HealthApiLambda",
            entry=str(backend_path),
            index="src/health_lambda.py",
            function_name=f"HealthApi-{env_name}",
            environment={**lambda_environment, "POWERTOOLS_SERVICE_NAME": "health-api"},
            memory_size=128,
            timeout=Duration.seconds(10),
        )

        tables = [
            company_table,
            user_table,
            company_user_table,
            feature_flags_table,
            idempotency_table,
            auth_attempts_table,
            runtime_config_table,
        ]
        self._grant_dynamodb_access(company_lambda, tables)
        self._grant_dynamodb_access(user_lambda, tables)
        self._grant_dynamodb_access(auth_lambda, tables)
        self._grant_dynamodb_access(health_lambda, tables)

        self._grant_cognito_admin(user_lambda, user_pool)
        self._grant_cognito_admin(auth_lambda, user_pool)
        self._grant_cognito_basic(company_lambda, user_pool)

        access_log_group = logs.LogGroup(
            self,
            "ApiAccessLogs",
            log_group_name=f"/aws/apigateway/InvoiceCodex-{env_name}",
            removal_policy=RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.THREE_DAYS,
        )

        api = apigateway.RestApi(
            self,
            "InvoiceApi",
            rest_api_name=f"InvoiceCodex-{env_name}",
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                allow_headers=apigateway.Cors.DEFAULT_HEADERS
                + ["Authorization", "x-idempotency-key", "content-type"],
            ),
            deploy_options=apigateway.StageOptions(
                stage_name=env_name,
                access_log_destination=apigateway.LogGroupLogDestination(
                    access_log_group
                ),
                access_log_format=apigateway.AccessLogFormat.json_with_standard_fields(
                    caller=False,
                    user=False,
                    http_method=True,
                    ip=True,
                    protocol=True,
                    request_time=True,
                    resource_path=True,
                    response_length=True,
                    status=True,
                ),
                metrics_enabled=True,
                logging_level=apigateway.MethodLoggingLevel.INFO,
                throttling_burst_limit=50,
                throttling_rate_limit=100,
            ),
        )

        authorizer = apigateway.CognitoUserPoolsAuthorizer(
            self,
            "InvoiceApiAuthorizer",
            cognito_user_pools=[user_pool],
        )

        company_integration = apigateway.LambdaIntegration(company_lambda)
        user_integration = apigateway.LambdaIntegration(user_lambda)
        auth_integration = apigateway.LambdaIntegration(auth_lambda)
        health_integration = apigateway.LambdaIntegration(health_lambda)

        health = api.root.add_resource("health")
        health.add_method(
            "GET",
            health_integration,
            authorization_type=apigateway.AuthorizationType.NONE,
        )

        companies = api.root.add_resource("companies")
        companies.add_method(
            "POST",
            company_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )
        companies.add_method(
            "GET",
            company_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )
        company_id = companies.add_resource("{companyId}")
        for method in ["GET", "PUT", "DELETE"]:
            company_id.add_method(
                method,
                company_integration,
                authorizer=authorizer,
                authorization_type=apigateway.AuthorizationType.COGNITO,
            )
        company_users = company_id.add_resource("users")
        company_users.add_method(
            "POST",
            company_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )
        company_users.add_method(
            "GET",
            company_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )

        users = api.root.add_resource("users")
        users.add_method(
            "POST",
            user_integration,
            authorization_type=apigateway.AuthorizationType.NONE,
        )
        users.add_method(
            "GET",
            user_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )
        user_id = users.add_resource("{userId}")
        for method in ["GET", "PUT", "DELETE"]:
            user_id.add_method(
                method,
                user_integration,
                authorizer=authorizer,
                authorization_type=apigateway.AuthorizationType.COGNITO,
            )
        user_companies = user_id.add_resource("companies")
        user_companies.add_method(
            "GET",
            user_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )

        idempotency_key_res = api.root.add_resource("idempotency-key")
        idempotency_key_res.add_method(
            "POST",
            user_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )

        feature_flags_res = api.root.add_resource("feature-flags")
        feature_flags_res.add_method(
            "GET",
            user_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )

        app_status = api.root.add_resource("app").add_resource("status")
        app_status.add_method(
            "GET",
            user_integration,
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
        )

        auth = api.root.add_resource("auth")
        auth_login = auth.add_resource("login")
        auth_logout = auth.add_resource("logout")
        auth_login.add_method(
            "POST",
            auth_integration,
            authorization_type=apigateway.AuthorizationType.NONE,
        )
        auth_logout.add_method(
            "POST",
            auth_integration,
            authorization_type=apigateway.AuthorizationType.NONE,
        )

        self.rest_api = api

        cdk.CfnOutput(self, "ApiUrl", value=api.url)

    def _create_table(
        self,
        id: str,
        *,
        table_name: str,
        partition_key: tuple[str, dynamodb.AttributeType],
        sort_key: tuple[str, dynamodb.AttributeType] | None = None,
        time_to_live_attribute: str | None = None,
    ) -> dynamodb.Table:
        kwargs: dict = {
            "table_name": table_name,
            "partition_key": dynamodb.Attribute(
                name=partition_key[0], type=partition_key[1]
            ),
            "billing_mode": dynamodb.BillingMode.PAY_PER_REQUEST,
            "removal_policy": RemovalPolicy.DESTROY,
        }
        if sort_key:
            kwargs["sort_key"] = dynamodb.Attribute(name=sort_key[0], type=sort_key[1])
        if time_to_live_attribute:
            kwargs["time_to_live_attribute"] = time_to_live_attribute
        return dynamodb.Table(self, id, **kwargs)

    def _create_lambda(
        self,
        id: str,
        *,
        entry: str,
        index: str,
        function_name: str,
        environment: dict[str, str],
        memory_size: int = 512,
        timeout: Duration = Duration.seconds(30),
        architecture: lambda_.Architecture = lambda_.Architecture.ARM_64,
    ) -> lambda_python.PythonFunction:
        return lambda_python.PythonFunction(
            self,
            id,
            entry=entry,
            index=index,
            handler="lambda_handler",
            runtime=lambda_.Runtime.PYTHON_3_11,
            memory_size=memory_size,
            timeout=timeout,
            tracing=lambda_.Tracing.ACTIVE,
            architecture=architecture,
            function_name=function_name,
            environment=environment,
            bundling=lambda_python.BundlingOptions(
                asset_excludes=[
                    ".venv",
                    "venv",
                    "__pycache__",
                    ".pytest_cache",
                    ".mypy_cache",
                    ".ruff_cache",
                    ".git",
                    "node_modules",
                    ".DS_Store",
                ]
            ),
        )

    def _grant_dynamodb_access(
        self,
        lambda_function: lambda_python.PythonFunction,
        tables: list[dynamodb.Table],
    ) -> None:
        for table in tables:
            table.grant_read_write_data(lambda_function)

    def _grant_cognito_admin(
        self, lambda_function: lambda_python.PythonFunction, user_pool: cognito.UserPool
    ) -> None:
        lambda_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "cognito-idp:AdminCreateUser",
                    "cognito-idp:AdminEnableUser",
                    "cognito-idp:AdminDisableUser",
                    "cognito-idp:AdminDeleteUser",
                    "cognito-idp:AdminInitiateAuth",
                    "cognito-idp:AdminUserGlobalSignOut",
                    "cognito-idp:AdminGetUser",
                    "cognito-idp:AdminUpdateUserAttributes",
                    "cognito-idp:ForgotPassword",
                    "cognito-idp:ConfirmForgotPassword",
                    "cognito-idp:ChangePassword",
                    "cognito-idp:GlobalSignOut",
                ],
                resources=[user_pool.user_pool_arn],
            )
        )

    def _grant_cognito_basic(
        self, lambda_function: lambda_python.PythonFunction, user_pool: cognito.UserPool
    ) -> None:
        lambda_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "cognito-idp:AdminCreateUser",
                    "cognito-idp:AdminEnableUser",
                    "cognito-idp:AdminDisableUser",
                    "cognito-idp:AdminDeleteUser",
                    "cognito-idp:AdminGetUser",
                    "cognito-idp:AdminUpdateUserAttributes",
                ],
                resources=[user_pool.user_pool_arn],
            )
        )
