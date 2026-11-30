# Deploy PAYRAKHSHAK to the AWS Free Tier.
# Requires the AWS CLI and SAM CLI, signed in to the student free-tier account.
# Default region is Mumbai so the demo sits close to the people it is for.

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aws.ps1"

# This account's region SCP allows Asia Pacific (Sydney) only. Mumbai is denied.
$Region = if ($env:AWS_REGION) { $env:AWS_REGION } else { "ap-southeast-2" }
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not (Get-Command sam -ErrorAction SilentlyContinue)) {
    if (Test-Path "C:\Program Files\Amazon\AWSSAMCLI\bin\sam.cmd") {
        Set-Alias -Name sam -Value "C:\Program Files\Amazon\AWSSAMCLI\bin\sam.cmd" -Scope Global -Force
    } else {
        throw "The SAM CLI is not installed. Install Amazon.SAM-CLI with winget, or run scripts\deploy-cli.ps1 instead."
    }
}

aws sts get-caller-identity --region $Region | Out-Host

$Probe = aws cloudformation list-stacks --region $Region --max-items 1 2>&1 | Out-String
if ($Probe -match "AccessDenied" -and $Probe -match "service control policy") {
    Write-Output ""
    Write-Output "This AWS account blocks CloudFormation (organization SCP). SAM cannot run here."
    Write-Output "Run:  powershell -ExecutionPolicy Bypass -File scripts\deploy-cli.ps1"
    Write-Output "Or create a personal Free Tier account that is not in that organization."
    exit 2
}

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

$ApiUrlRaw = Read-OutputValue "ApiUrl"
if (-not $ApiUrlRaw) {
    throw "The CloudFormation stack did not finish. Read the red errors above. If you see AccessDenied on cloudformation:*, run scripts\deploy-cli.ps1 instead."
}
$ApiUrl = $ApiUrlRaw.TrimEnd("/")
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
