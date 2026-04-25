$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot

docker compose `
  --project-directory $root `
  -f (Join-Path $root "docker-compose.yml") `
  down --remove-orphans
