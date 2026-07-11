# Bootstrap and deploy

## Preconditions

Obtain explicit approval for IAM bootstrap, material AWS cost, DNS changes, and paid external providers. Use a named AWS IAM Identity Center/SSO profile with temporary credentials. Record the approved AWS account ID, repository `owner/name`, cost centre, and protected GitHub Environment (`poc`). No root credentials or long-lived access keys are permitted.

## One-time bootstrap

1. Authenticate and verify the identity without displaying any credential:

   ```bash
   aws sso login --profile governed-evidence-poc
   AWS_PROFILE=governed-evidence-poc aws sts get-caller-identity
   ```

2. Review `infra/bootstrap`, then run the guarded bootstrap:

   ```bash
   export AWS_PROFILE=governed-evidence-poc
   export EXPECTED_AWS_ACCOUNT_ID=123456789012
   export STATE_BUCKET_NAME=123456789012-governed-evidence-poc-tfstate
   export GITHUB_REPOSITORY=owner/graphrag-practice
   export BOOTSTRAP_APPROVED=yes-after-human-approval
   ./scripts/bootstrap-aws.sh
   ```

3. In the protected GitHub `poc` Environment, require reviewers and restrict deployment branches to `main`. Add only these non-secret variables: `AWS_DEPLOY_ROLE_ARN`, `TF_STATE_BUCKET`, `TF_STATE_KMS_KEY_ARN`, `TF_LOCK_TABLE`, `CORPUS_RELEASE`, `SCHEMA_VERSION`, and optionally `ALARM_EMAIL`. Do not add AWS access keys.

4. If live OpenAI or Aura is explicitly selected, register its JSON secret with `scripts/configure-external-secret.sh`; fake LLM and PostgreSQL graph are defaults.

## Deploy

Merge through reviewed CI. The main-branch workflow waits at the protected environment approval, assumes the repository/environment-scoped OIDC role, creates ECR repositories, and pushes commit-addressed immutable images. It applies a saved infrastructure plan with service counts at zero, obtains the provisioned Cognito/CloudFront coordinates, compiles and pushes a separate immutable Cognito-configured web image, then applies a second saved service-activation plan. Finally it stores a deployment manifest in the encrypted artifact bucket and checks `/healthz`.

The domain-neutral POC uses CloudFront's default `*.cloudfront.net` certificate. AWS fixes the minimum-protocol setting for that certificate and reports `TLSv1`; use a controlled custom domain with an ACM certificate before production so the distribution can enforce `TLSv1.2_2021` explicitly.

The public endpoint is CloudFront HTTPS with WAF. The ALB accepts only CloudFront origin addresses and a secret origin header. API routes validate Cognito bearer JWTs and tenant context in the application. The web app must complete Cognito authorization-code/PKCE before exposing authenticated content. `/healthz` and `/readyz` contain no sensitive state.

Retrieve the one-time seeded assessor login only from an authorized operator session:

```bash
secret_arn=$(aws secretsmanager list-secrets --query "SecretList[?ends_with(Name, '/poc-assessor-login')].ARN | [0]" --output text)
aws secretsmanager get-secret-value --secret-id "$secret_arn" --query SecretString --output text | jq
```

The user is `assessor.poc@example.invalid`, mapped by signed immutable `custom:app_user_id=assessor-demo` and `custom:tenant_id=tenant-demo`. Cognito forces replacement of the generated temporary password at first sign-in. Rotate/delete the stored bootstrap value after successful enrollment.

## Known bootstrap sequencing

ECS cannot launch an image before it exists. The deployment workflow deliberately targets only KMS/ECR first, pushes images, then performs a full saved-plan apply. A partial first apply is not an application deployment and must not be advertised as one.
