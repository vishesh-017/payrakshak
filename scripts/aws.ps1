# Resolve the AWS CLI after a fresh install (current PATH may be stale).
$AwsCli = $null
if (Get-Command aws -ErrorAction SilentlyContinue) {
    $AwsCli = (Get-Command aws).Source
} elseif (Test-Path "C:\Program Files\Amazon\AWSCLIV2\aws.exe") {
    $AwsCli = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
}
if (-not $AwsCli) {
    throw "The AWS CLI is not installed. Install Amazon.AWSCLI with winget, then open a new PowerShell window."
}
Set-Alias -Name aws -Value $AwsCli -Scope Global -Force

function Invoke-AwsProbe {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$AwsArgs)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    $null = & $AwsCli @AwsArgs 2>&1
    $exit = $LASTEXITCODE
    $ErrorActionPreference = $previous
    return $exit
}

function Invoke-AwsRequired {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$AwsArgs)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    $output = & $AwsCli @AwsArgs 2>&1 | ForEach-Object {
        if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.ToString() } else { "$_" }
    }
    $exit = $LASTEXITCODE
    $ErrorActionPreference = $previous
    if ($exit -ne 0) {
        $joined = ($AwsArgs -join " ")
        $text = ($output -join "`n")
        throw "AWS CLI failed (exit $exit): aws $joined`n$text"
    }
    return $output
}