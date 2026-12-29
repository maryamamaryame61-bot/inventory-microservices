$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

function K {
    kubectl @args
    if ($LASTEXITCODE -ne 0) {
        throw "Erreur kubectl"
    }
}

if ((kubectl config current-context) -ne "minikube") {
    throw "Le contexte Minikube est requis."
}

K wait --for=condition=Ready node --all --timeout=180s

Write-Host "1. Configuration des secrets"
& "$PSScriptRoot/setup-secrets.ps1"

K get secret inventory-secrets inventory-mtls
K get configmap postgres-init

Write-Host "2. PostgreSQL"
K apply -f kubernetes/postgres.yaml
K rollout status deployment/postgres --timeout=600s

Write-Host "3. Kafka"
K apply -f kubernetes/kafka.yaml
K rollout status deployment/kafka --timeout=600s

Write-Host "4. Inventory"
K apply -f kubernetes/service.yaml
K apply -f kubernetes/deployment.yaml
K rollout status deployment/inventory-service --timeout=600s

Write-Host "5. CQRS"
K apply -f kubernetes/cqrs.yaml

Write-Host "6. NGINX"
K create configmap nginx-config --from-file=nginx.conf=kubernetes/nginx-stable.conf --dry-run=client -o yaml | kubectl apply -f -
K apply -f kubernetes/nginx-deployment.yaml
K rollout restart deployment/nginx-load-balancer

Write-Host "7. HPA"
K apply -f kubernetes/hpa.yaml

Write-Host "Etat des ressources"
K get pods
K get services
K get hpa
K get pvc
