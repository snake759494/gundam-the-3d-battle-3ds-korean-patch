$root = Split-Path $PSScriptRoot -Parent
Get-Process azahar -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($root) } | Stop-Process -Force
