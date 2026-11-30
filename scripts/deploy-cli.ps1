# Deploy PAYRAKHSHAK without CloudFormation or SAM.
# Use this when the account has an organization SCP that blocks cloudformation:*.
# Campus to Cloud still needs a live prototype on Lambda, API Gateway, DynamoDB, S3, and Amplify.

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aws.ps1"

# This account's region SCP allows Asia Pacific (Sydney) only. Mumbai is denied.
$Region = if ($env:AWS_REGION) { $env:AWS_REGION } else { "ap-southeast-2" }
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Identity = Invoke-AwsRequired sts get-caller-identity --region $Region | ConvertFrom-Json
$Account = $Identity.Account
$Prefix = "payrakhshak"
$ComplaintsTable = "$Prefix-complaints"
$ReportsTable = "$Prefix-reports"
$Bucket = "$Prefix-artifacts-$Account".ToLower()
$RoleName = "$Prefix-lambda"
$FunctionName = "$Prefix-api"
$ApiName = $Prefix
$StatePath = Join-Path $Root "infra\deployed.state.json"

function Save-State([hashtable]$Data) {
    $dir = Split-Path $StatePath -Parent
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    ($Data | ConvertTo-Json -Depth 6) | Set-Content -Path $StatePath -Encoding utf8
}

function Load-State() {
    if (-not (Test-Path $StatePath)) { return @{} }
    return (Get-Content $StatePath -Raw | ConvertFrom-Json)
}

function Test-Table([string]$Name) {
    # Missing tables print to stderr; that is normal on the first deploy.
    return (Invoke-AwsProbe dynamodb describe-table --table-name $Name --region $Region) -eq 0
}

Write-Output "Account $Account in $Region"
Write-Output "Deploying without CloudFormation because this account cannot use SAM stacks."

if (-not (Test-Table $ComplaintsTable)) {
    Invoke-AwsRequired dynamodb create-table --region $Region `
        --table-name $ComplaintsTable `
        --attribute-definitions "AttributeName=id,AttributeType=S" `
        --key-schema "AttributeName=id,KeyType=HASH" `
        --billing-mode PROVISIONED `
        --provisioned-throughput "ReadCapacityUnits=5,WriteCapacityUnits=5" | Out-Null
    Write-Output "Created DynamoDB table $ComplaintsTable"
} else {
    Write-Output "DynamoDB table $ComplaintsTable already exists"
}

if (-not (Test-Table $ReportsTable)) {
    Invoke-AwsRequired dynamodb create-table --region $Region `
        --table-name $ReportsTable `
        --attribute-definitions "AttributeName=id,AttributeType=S" `
        --key-schema "AttributeName=id,KeyType=HASH" `
        --billing-mode PROVISIONED `
        --provisioned-throughput "ReadCapacityUnits=5,WriteCapacityUnits=5" | Out-Null
    Write-Output "Created DynamoDB table $ReportsTable"
} else {
    Write-Output "DynamoDB table $ReportsTable already exists"
}

$BucketExists = (Invoke-AwsProbe s3api head-bucket --bucket $Bucket --region $Region) -eq 0

if (-not $BucketExists) {
    if ($Region -eq "us-east-1") {
        Invoke-AwsRequired s3api create-bucket --bucket $Bucket --region $Region | Out-Null
    } else {
        Invoke-AwsRequired s3api create-bucket --bucket $Bucket --region $Region `
            --create-bucket-configuration LocationConstraint=$Region | Out-Null
    }
    Write-Output "Created S3 bucket $Bucket"
} else {
    Write-Output "S3 bucket $Bucket already exists"
}

Invoke-AwsRequired s3api put-public-access-block --bucket $Bucket --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true" | Out-Null
$EncryptionFile = Join-Path $env:TEMP "payrakhshak-sse.json"
Set-Content -Path $EncryptionFile -Encoding ascii -Value '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
Invoke-AwsRequired s3api put-bucket-encryption --bucket $Bucket --server-side-encryption-configuration "file://$EncryptionFile" | Out-Null

$TrustFile = Join-Path $env:TEMP "payrakhshak-trust.json"
Set-Content -Path $TrustFile -Encoding ascii -Value '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
$Trust = "file://$TrustFile"
if ((Invoke-AwsProbe iam get-role --role-name $RoleName) -eq 0) {
    $RoleArn = Invoke-AwsRequired iam get-role --role-name $RoleName --query Role.Arn --output text
    Write-Output "IAM role $RoleName already exists"
} else {
    try {
        Invoke-AwsRequired iam create-role --role-name $RoleName --assume-role-policy-document $Trust | Out-Null
    } catch {
        throw "Could not create IAM role. $($_.Exception.Message)"
    }
    Invoke-AwsRequired iam attach-role-policy --role-name $RoleName `
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole | Out-Null
    Write-Output "Created IAM role $RoleName (wait a few seconds for IAM to settle)"
    Start-Sleep -Seconds 10
    $RoleArn = Invoke-AwsRequired iam get-role --role-name $RoleName --query Role.Arn --output text
}

$PolicyName = "$Prefix-lambda-data"
$PolicyDoc = @"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem","dynamodb:PutItem","dynamodb:DeleteItem","dynamodb:Scan","dynamodb:BatchWriteItem"],
      "Resource": [
        "arn:aws:dynamodb:${Region}:${Account}:table/${ComplaintsTable}",
        "arn:aws:dynamodb:${Region}:${Account}:table/${ReportsTable}"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject","s3:GetObject","s3:DeleteObject","s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::${Bucket}",
        "arn:aws:s3:::${Bucket}/*"
      ]
    }
  ]
}
"@
$PolicyFile = Join-Path $env:TEMP "payrakhshak-role-policy.json"
Set-Content -Path $PolicyFile -Encoding ascii -Value $PolicyDoc.Trim()
Invoke-AwsRequired iam put-role-policy --role-name $RoleName --policy-name $PolicyName --policy-document "file://$PolicyFile" | Out-Null

$ZipPath = Join-Path $Root "lambda.zip"
$Stage = Join-Path $env:TEMP "payrakhshak-lambda"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Path $Stage | Out-Null
Get-ChildItem (Join-Path $Root "src") -File -Filter "*.py" | Copy-Item -Destination $Stage
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
Push-Location $Stage
Compress-Archive -Path * -DestinationPath $ZipPath
Pop-Location

$EnvBlock = "Variables={COMPLAINTS_TABLE=$ComplaintsTable,REPORTS_TABLE=$ReportsTable,SNAPSHOT_BUCKET=$Bucket,EVIDENCE_BUCKET=$Bucket}"

$FunctionExists = (Invoke-AwsProbe lambda get-function --function-name $FunctionName --region $Region) -eq 0

if (-not $FunctionExists) {
    Invoke-AwsRequired lambda create-function --region $Region `
        --function-name $FunctionName `
        --runtime python3.12 `
        --role $RoleArn `
        --handler server.lambda_handler `
        --zip-file "fileb://$ZipPath" `
        --timeout 30 `
        --memory-size 256 `
        --environment $EnvBlock | Out-Null
    Write-Output "Created Lambda $FunctionName"
} else {
    Invoke-AwsRequired lambda update-function-code --region $Region --function-name $FunctionName --zip-file "fileb://$ZipPath" | Out-Null
    Invoke-AwsRequired lambda update-function-configuration --region $Region --function-name $FunctionName `
        --timeout 30 --memory-size 256 --environment $EnvBlock | Out-Null
    Write-Output "Updated Lambda $FunctionName"
}

$Saved = Load-State
$ApiId = $Saved.ApiId
if (-not $ApiId) {
    $CorsFile = Join-Path $env:TEMP "payrakhshak-cors.json"
    Set-Content -Path $CorsFile -Encoding ascii -Value '{"AllowOrigins":["*"],"AllowMethods":["GET","POST","OPTIONS"],"AllowHeaders":["content-type","authorization"],"MaxAge":300}'
    $ApiId = Invoke-AwsRequired apigatewayv2 create-api --region $Region --name $ApiName --protocol-type HTTP `
        --cors-configuration "file://$CorsFile" --query ApiId --output text
    $FnArn = Invoke-AwsRequired lambda get-function --function-name $FunctionName --region $Region --query Configuration.FunctionArn --output text
    $IntegrationId = Invoke-AwsRequired apigatewayv2 create-integration --region $Region --api-id $ApiId `
        --integration-type AWS_PROXY --integration-uri $FnArn --payload-format-version "2.0" `
        --query IntegrationId --output text
    Invoke-AwsRequired apigatewayv2 create-route --region $Region --api-id $ApiId `
        --route-key "ANY /api/{proxy+}" --target "integrations/$IntegrationId" | Out-Null
    Invoke-AwsRequired apigatewayv2 create-stage --region $Region --api-id $ApiId --stage-name '$default' --auto-deploy | Out-Null
    $SourceArn = "arn:aws:execute-api:${Region}:${Account}:${ApiId}/*/*"
    if ((Invoke-AwsProbe lambda add-permission --region $Region --function-name $FunctionName `
            --statement-id apigw-invoke --action lambda:InvokeFunction `
            --principal apigateway.amazonaws.com --source-arn $SourceArn) -ne 0) {
        Write-Output "Lambda permission for API Gateway may already exist"
    }
    Write-Output "Created HTTP API $ApiId"
} else {
    Write-Output "Reusing HTTP API $ApiId"
}

$ApiUrl = "https://${ApiId}.execute-api.${Region}.amazonaws.com".TrimEnd("/")

$AppId = $Saved.AmplifyAppId
if (-not $AppId) {
  $Apps = Invoke-AwsRequired amplify list-apps --region $Region --query "apps[?name=='$Prefix'].appId" --output text
  if ($Apps) {
    $AppId = $Apps.Split()[0]
  } else {
    $AppId = Invoke-AwsRequired amplify create-app --region $Region --name $Prefix --platform WEB `
      --description "PAYRAKHSHAK citizen complaint dashboard" --query app.appId --output text
    Invoke-AwsRequired amplify create-branch --region $Region --app-id $AppId --branch-name main `
      --stage PRODUCTION --enable-auto-build false | Out-Null
    Write-Output "Created Amplify app $AppId"
  }
} else {
    Write-Output "Reusing Amplify app $AppId"
}

$Dashboard = "https://main.$AppId.amplifyapp.com"
Save-State @{
    Account = $Account
    Region = $Region
    ApiId = $ApiId
    ApiUrl = $ApiUrl
    AmplifyAppId = $AppId
    DashboardUrl = $Dashboard
    ComplaintsTable = $ComplaintsTable
    ReportsTable = $ReportsTable
    Bucket = $Bucket
}

Set-Content -Path "frontend/config.js" -Value "window.PAYRAKH_API = `"$ApiUrl`";" -Encoding utf8

$Dist = Join-Path $Root "dist"
if (Test-Path $Dist) { Remove-Item $Dist -Recurse -Force }
New-Item -ItemType Directory -Path $Dist | Out-Null
Copy-Item frontend/index.html, frontend/styles.css, frontend/app.js, frontend/config.js -Destination $Dist
$DistZip = Join-Path $Root "dist.zip"
if (Test-Path $DistZip) { Remove-Item $DistZip -Force }
Compress-Archive -Path (Join-Path $Dist "*") -DestinationPath $DistZip

$Deployment = Invoke-AwsRequired amplify create-deployment --app-id $AppId --branch-name main --region $Region | ConvertFrom-Json
curl.exe --fail --show-error -X PUT -H "Content-Type: application/zip" --upload-file $DistZip $Deployment.zipUploadUrl
if ($LASTEXITCODE -ne 0) { throw "Amplify did not accept the dashboard zip." }
Invoke-AwsRequired amplify start-deployment --app-id $AppId --branch-name main --job-id $Deployment.jobId --region $Region | Out-Null

Write-Output ""
Write-Output "API       $ApiUrl"
Write-Output "Dashboard $Dashboard"
Write-Output "Paste the dashboard URL into Techfest. This deploy used the AWS CLI only, not CloudFormation."