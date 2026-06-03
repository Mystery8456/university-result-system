# Minimal script: create folders and docker-compose.yml only
@('nginx','auth_service','user_management_service','result_management_service','notification_service') | ForEach-Object { New-Item -ItemType Directory -Force $_ | Out-Null }

$compose = @"
version: "3.8"
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    networks:
      - backend
networks:
  backend:
"@
Set-Content -Path "docker-compose.yml" -Value $compose -Encoding UTF8
Write-Host "Basic structure created. Now run 'docker compose up -d --build' (though services are incomplete)."
