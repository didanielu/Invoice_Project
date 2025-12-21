

source .venv/bin/activate
export AWS_PROFILE=ddpp-account

synth and deploy: cdk synth -c env=qa && cdk deploy -c env=qa


rm -rf ./cdk.out/

pytest tests

coverage run -m pytest && coverage report


-c frontend_repo=org/repo -c frontend_codestar_connection_arn=arn:aws:codestar-connections:...

Copia .env.example a .env.local y ajusta:
NEXT_PUBLIC_API_BASE=https://1xm4vb2rvj.execute-api.us-east-1.amazonaws.com/qa (o el que tengas activo).
NEXT_PUBLIC_COGNITO_USER_POOL_ID y NEXT_PUBLIC_COGNITO_CLIENT_ID del deploy.
NEXT_PUBLIC_COGNITO_DOMAIN y NEXT_PUBLIC_HOSTED_UI_CALLBACK_URL si quieres probar los botones sociales; si no, puedes dejarlos vacíos y usar solo login nativo.
