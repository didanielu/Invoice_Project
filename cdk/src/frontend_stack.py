from __future__ import annotations

import aws_cdk as cdk
from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_codebuild as codebuild,
    aws_codepipeline as codepipeline,
    aws_codepipeline_actions as cpactions,
    aws_iam as iam,
    aws_s3 as s3,
)
from constructs import Construct


class FrontendStack(Stack):
    """Deploy static Next.js export to S3+CloudFront via CodePipeline (Bitbucket connection)."""

    def __init__(
        self, scope: Construct, construct_id: str, *, env_name: str, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        repo = self.node.try_get_context("frontend_repo") or ""
        branch = self.node.try_get_context("frontend_branch") or "main"
        connection_arn = (
            self.node.try_get_context("frontend_codestar_connection_arn") or ""
        )
        if not repo or not connection_arn:
            raise ValueError(
                "frontend_repo and frontend_codestar_connection_arn context values are required for FrontendStack"
            )

        removal_policy = (
            RemovalPolicy.DESTROY if env_name != "prd" else RemovalPolicy.RETAIN
        )

        site_bucket = s3.Bucket(
            self,
            "FrontendBucket",
            bucket_name=None,  # let AWS name it; avoids clashes across envs
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            versioned=True,
            removal_policy=removal_policy,
            auto_delete_objects=env_name != "prd",
        )

        oai = cloudfront.OriginAccessIdentity(self, "FrontendOAI")
        site_bucket.grant_read(oai)

        distribution = cloudfront.Distribution(
            self,
            "FrontendDistribution",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3Origin(site_bucket, origin_access_identity=oai),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            ),
            default_root_object="index.html",
            price_class=cloudfront.PriceClass.PRICE_CLASS_100,
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=404,
                    response_http_status=200,
                    response_page_path="/index.html",
                    ttl=Duration.seconds(30),
                )
            ],
        )

        source_output = codepipeline.Artifact()
        build_output = codepipeline.Artifact("BuildOutput")

        project = codebuild.PipelineProject(
            self,
            "FrontendBuild",
            environment=codebuild.BuildEnvironment(
                build_image=codebuild.LinuxBuildImage.STANDARD_7_0,
                compute_type=codebuild.ComputeType.SMALL,
            ),
            environment_variables={
                "NEXT_PUBLIC_API_BASE": codebuild.BuildEnvironmentVariable(
                    value=self.node.try_get_context("frontend_api_base") or ""
                ),
                "NEXT_PUBLIC_COGNITO_USER_POOL_ID": codebuild.BuildEnvironmentVariable(
                    value=self.node.try_get_context("frontend_user_pool_id") or ""
                ),
                "NEXT_PUBLIC_COGNITO_CLIENT_ID": codebuild.BuildEnvironmentVariable(
                    value=self.node.try_get_context("frontend_user_pool_client_id")
                    or ""
                ),
                "NEXT_PUBLIC_COGNITO_DOMAIN": codebuild.BuildEnvironmentVariable(
                    value=self.node.try_get_context("frontend_cognito_domain") or ""
                ),
                "NEXT_PUBLIC_HOSTED_UI_CALLBACK_URL": codebuild.BuildEnvironmentVariable(
                    value=self.node.try_get_context("frontend_hostedui_callback") or ""
                ),
            },
            build_spec=codebuild.BuildSpec.from_object(
                {
                    "version": "0.2",
                    "phases": {
                        "install": {"commands": ["npm ci"]},
                        "build": {
                            "commands": [
                                "npm run build",
                                "npm run export",
                            ]
                        },
                    },
                    "artifacts": {
                        "base-directory": "out",
                        "files": ["**/*"],
                    },
                    "cache": {"paths": ["node_modules/**/*"]},
                }
            ),
        )

        source_action = cpactions.CodeStarConnectionsSourceAction(
            action_name="Source",
            owner=repo.split("/")[0],
            repo=repo.split("/")[1],
            branch=branch,
            connection_arn=connection_arn,
            output=source_output,
        )

        build_action = cpactions.CodeBuildAction(
            action_name="Build",
            project=project,
            input=source_output,
            outputs=[build_output],
        )

        deploy_action = cpactions.S3DeployAction(
            action_name="Deploy",
            input=build_output,
            bucket=site_bucket,
        )

        invalidate_action = cpactions.CloudFrontInvalidateCacheAction(
            action_name="InvalidateCache",
            distribution=distribution,
            distribution_paths=["/*"],
            run_order=2,
        )

        pipeline = codepipeline.Pipeline(
            self,
            "FrontendPipeline",
            stages=[
                codepipeline.StageProps(stage_name="Source", actions=[source_action]),
                codepipeline.StageProps(stage_name="Build", actions=[build_action]),
                codepipeline.StageProps(
                    stage_name="Deploy", actions=[deploy_action, invalidate_action]
                ),
            ],
        )

        # Allow pipeline to create invalidations
        distribution.grant_create_invalidation(iam.ArnPrincipal(pipeline.role.role_arn))

        cdk.CfnOutput(self, "FrontendBucketName", value=site_bucket.bucket_name)
        cdk.CfnOutput(
            self,
            "FrontendDistributionDomain",
            value=distribution.distribution_domain_name,
        )
