# =============================================================================
# restore_database.ps1
# Automated PostgreSQL database restore script for Windows environments.
# =============================================================================
param(
    [Parameter(Mandatory=$true)]
    [string]$BackupFile
)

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

if (-not (Test-Path $BackupFile)) {
    Write-Error "Backup file not found at: $BackupFile"
    Exit 1
}

Write-Host "Restoring backup $BackupFile to database $db on host $host..."
$env:PGPASSWORD = $pass

# Run reset script first to clear out schemas cleanly if reset operations exists
$resetFile = Join-Path $PSScriptRoot "05_reset_operations.sql"
if (Test-Path $resetFile) {
    Write-Host "Cleaning up existing database objects..."
    psql -h $host -p $port -U $user -d $db -f $resetFile | Out-Null
}

psql -h $host -p $port -U $user -d $db -f $BackupFile

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database restore completed successfully!"
} else {
    Write-Error "❌ psql execution failed."
    Exit 1
}
