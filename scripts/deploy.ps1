# Deploy PAYRAKHSHAK to the AWS Free Tier.
# Requires the AWS CLI and SAM CLI, signed in to the student free-tier account.
# Default region is Mumbai so the demo sits close to the people it is for.

$ErrorActionPreference = "Stop"
$Region = if ($env:AWS_REGION) { $env:AWS_REGION } else { "ap-south-1" }
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    throw "The AWS CLI is not installed. Install it, then run: aws configure"
}
if (-not (Get-Command sam -ErrorAction SilentlyContinue)) {
    throw "The SAM CLI is not installed. Install AWS SAM CLI, then run this script again."
}

aws sts get-caller-identity --region $Region | Out-Host

sam build --template-file infra/template.yaml
sam deploy `
    --template-file .aws-sam/build/template.yaml `
    --stack-name payrakhshak `
    --region $Region `
    --capabilities CAPABILITY_IAM `
    --resolve-s3 `
    --no-confirm-changeset `
    --no-fail-on-empty-changeset

function Read-OutputValue([string]$Key) {
    return aws cloudformation describe-stacks `
        --stack-name payrakhshak `
        --region $Region `
        --query "Stacks[0].Outputs[?OutputKey=='$Key'].OutputValue" `
        --output text
}

$ApiUrl = (Read-OutputValue "ApiUrl").TrimEnd("/")
$AppId = Read-OutputValue "AmplifyAppId"
$Dashboard = Read-OutputValue "DashboardUrl"

Set-Content -Path "frontend/config.js" -Value "window.PAYRAKH_API = `"$ApiUrl`";" -Encoding utf8

$Stage = Join-Path $Root "dist"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Path $Stage | Out-Null
Copy-Item frontend/index.html, frontend/styles.css, frontend/app.js, frontend/config.js -Destination $Stage
$Zip = Join-Path $Root "dist.zip"
if (Test-Path $Zip) { Remove-Item $Zip -Force }
Compress-Archive -Path (Join-Path $Stage "*") -DestinationPath $Zip

$Deployment = aws amplify create-deployment --app-id $AppId --branch-name main --region $Region | ConvertFrom-Json
curl.exe --fail --show-error -X PUT -H "Content-Type: application/zip" --upload-file $Zip $Deployment.zipUploadUrl
if ($LASTEXITCODE -ne 0) { throw "Amplify did not accept the dashboard zip." }
aws amplify start-deployment --app-id $AppId --branch-name main --job-id $Deployment.jobId --region $Region | Out-Host

Write-Output ""
Write-Output "API       $ApiUrl"
Write-Output "Dashboard $Dashboard"
Write-Output "Paste the dashboard URL into the Techfest submission. It is the live prototype."
