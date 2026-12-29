$ErrorActionPreference = "Stop"

if ((kubectl config current-context) -ne "minikube") {
    throw "Le contexte Minikube est requis."
}

$jwt = ((Get-Content .env | Where-Object {
    $_ -match "^JWT_SECRET="
} | Select-Object -First 1) -split "=", 2)[1]

if (-not $jwt) {
    throw "JWT_SECRET manquant dans .env"
}

kubectl create secret generic inventory-secrets `
    --from-literal="JWT_SECRET=$jwt" `
    --from-literal="DB_PASSWORD=inventory_dev_password" `
    --dry-run=client -o yaml | kubectl apply -f -

kubectl create secret generic inventory-mtls `
    --from-file=inventory-backend/certs/ca.crt `
    --from-file=inventory-backend/certs/server.crt `
    --from-file=inventory-backend/certs/server.key `
    --dry-run=client -o yaml | kubectl apply -f -

kubectl create configmap postgres-init `
    --from-file=inventory-backend/init.sql `
    --dry-run=client -o yaml | kubectl apply -f -
