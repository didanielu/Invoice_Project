

source .venv/bin/activate
export AWS_PROFILE=ddpp-account

synth and deploy: cdk synth -c env=qa && cdk deploy -c env=qa


rm -rf ./cdk.out/

pytest tests

coverage run -m pytest && coverage report
