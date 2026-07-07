# =============================================================================
# backup_database.ps1
# Automated PostgreSQL database backup script for Windows environments.
# =============================================================================

# Locate project root and load env
$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$envFile = Join-Path $projectRoot ".env"

if (Test-Path $envFile) {
    Get-Content $envFile | Foreach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#")) {
            $parts = $line.Split("=", 2)
            if ($parts.Length -eq 2) {
                $envVar = $parts[0].Trim()
                $envVal = $parts[1].Trim()
                [System.Environment]::SetEnvironmentVariable($envVar, $envVal)
            }
        }
    }
}

$dbUrl = $env:DATABASE_URL
if (-not $dbUrl) {
    Write-Error "DATABASE_URL environment variable is not defined."
    Exit 1
}

# Parse postgresql connection URL
if ($dbUrl -match 'postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)') {
    $user = $Matches[1]
    $pass = $Matches[2]
    $host = $Matches[3]
    $port = if ($Matches[4]) { $Matches[4] } else { 5432 }
    $db = $Matches[5]
} else {
    Write-Error "Could not parse DATABASE_URL: $dbUrl"
    Exit 1
}

# Ensure backups directory exists
$backupDir = Join-Path $PSScriptRoot "backups"
if (-not (Test-Path $backupDir)) {
    New-Item -ItemType Directory -Path $backupDir | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFile = Join-Path $backupDir "autonomous_bi_$timestamp.sql"

Write-Host "Backing up database $db from host $host..."
$env:PGPASSWORD = $pass
pg_dump -h $host -p $port -U $user -d $db -F p -f $backupFile

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Backup completed successfully: $backupFile"
} else {
    Write-Error "❌ pg_dump execution failed."
    Exit 1
}
