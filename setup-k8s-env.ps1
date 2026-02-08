# PowerShell script for setting up Todo Chatbot Docker and Kubernetes environment

Write-Host "===========================================" -ForegroundColor Green
Write-Host "Todo Chatbot - Docker & Kubernetes Setup" -ForegroundColor Green
Write-Host "===========================================" -ForegroundColor Green

# Check if Docker is running
Write-Host "Checking if Docker is running..." -ForegroundColor Yellow
try {
    $dockerInfo = docker info 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Docker is running" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Docker is not running. Please start Docker Desktop and try again." -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "ERROR: Docker is not running. Please start Docker Desktop and try again." -ForegroundColor Red
    exit 1
}

# Check if Minikube is installed
Write-Host "Checking if Minikube is installed..." -ForegroundColor Yellow
if (Get-Command minikube -ErrorAction SilentlyContinue) {
    Write-Host "✓ Minikube is installed" -ForegroundColor Green
    minikube version
} else {
    Write-Host "ERROR: Minikube is not installed. Please install Minikube first." -ForegroundColor Red
    exit 1
}

# Check if kubectl is installed
Write-Host "Checking if kubectl is installed..." -ForegroundColor Yellow
if (Get-Command kubectl -ErrorAction SilentlyContinue) {
    Write-Host "✓ kubectl is installed" -ForegroundColor Green
    kubectl version --client
} else {
    Write-Host "ERROR: kubectl is not installed. Please install kubectl first." -ForegroundColor Red
    exit 1
}

# Check if Helm is installed
Write-Host "Checking if Helm is installed..." -ForegroundColor Yellow
if (Get-Command helm -ErrorAction SilentlyContinue) {
    Write-Host "✓ Helm is installed" -ForegroundColor Green
    helm version --short
} else {
    Write-Host "ERROR: Helm is not installed. Please install Helm first." -ForegroundColor Red
    exit 1
}

# Start Minikube cluster with Docker driver and sufficient resources
Write-Host "Starting Minikube cluster with Docker driver..." -ForegroundColor Yellow
minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g

# Verify Minikube cluster is running
Write-Host "Verifying Minikube cluster status..." -ForegroundColor Yellow
minikube status

# Enable ingress addon for routing
Write-Host "Enabling ingress addon..." -ForegroundColor Yellow
minikube addons enable ingress

# Verify kubectl can connect to the cluster
Write-Host "Verifying kubectl connection to Minikube..." -ForegroundColor Yellow
kubectl cluster-info

# Check if kubectl-ai plugin is installed
Write-Host "Checking if kubectl-ai plugin is installed..." -ForegroundColor Yellow
$kubectlAiExists = kubectl plugin list | Select-String "ai"
if ($kubectlAiExists) {
    Write-Host "✓ kubectl-ai plugin is already installed" -ForegroundColor Green
    kubectl ai version
} else {
    Write-Host "Installing kubectl-ai plugin..." -ForegroundColor Yellow
    
    # Determine OS and architecture
    $OS_TYPE = "windows"
    $ARCH = "amd64"  # Assuming x64 architecture for Windows
    
    $PLUGIN_NAME = "kubectl-ai"
    $DOWNLOAD_URL = "https://github.com/sozercan/kubectl-ai/releases/latest/download/${PLUGIN_NAME}_${OS_TYPE}_${ARCH}.tar.gz"
    
    Write-Host "Downloading kubectl-ai from: $DOWNLOAD_URL" -ForegroundColor Yellow
    $tempFile = Join-Path $env:TEMP "${PLUGIN_NAME}.tar.gz"
    Invoke-WebRequest -Uri $DOWNLOAD_URL -OutFile $tempFile
    
    # Extract the downloaded archive
    $extractDir = Join-Path $env:TEMP "${PLUGIN_NAME}_extract"
    New-Item -ItemType Directory -Force -Path $extractDir
    tar -xzf $tempFile -C $extractDir
    
    # Determine kubectl plugins directory
    $KUBECTL_PLUGINS_DIR = Join-Path $env:USERPROFILE ".kube/plugins"
    New-Item -ItemType Directory -Force -Path $KUBECTL_PLUGINS_DIR
    
    # Find the executable file and move it to the plugins directory
    $exeFile = Get-ChildItem -Path $extractDir -Filter "${PLUGIN_NAME}.exe" -Recurse | Select-Object -First 1
    if ($exeFile) {
        $destPath = Join-Path $KUBECTL_PLUGINS_DIR $exeFile.Name
        Copy-Item $exeFile.FullName $destPath
        Write-Host "✓ kubectl-ai plugin installed successfully" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Could not find kubectl-ai executable in the downloaded archive" -ForegroundColor Red
        exit 1
    }
    
    # Clean up
    Remove-Item $tempFile
    Remove-Item $extractDir -Recurse
}

# Build Docker images for the application
Write-Host "Building Docker images for the application..." -ForegroundColor Yellow
Set-Location ..

# Build backend image
Write-Host "Building backend image..." -ForegroundColor Yellow
docker build -t todo-backend:latest ./backend-task-api

# Build frontend image
Write-Host "Building frontend image..." -ForegroundColor Yellow
docker build -t todo-frontend:latest ./frontend

Write-Host "✓ Docker images built successfully" -ForegroundColor Green

# Load images into Minikube
Write-Host "Loading images into Minikube..." -ForegroundColor Yellow
minikube image load todo-backend:latest
minikube image load todo-frontend:latest

Write-Host "✓ Images loaded into Minikube" -ForegroundColor Green

# Deploy the application using kubectl
Write-Host "Deploying application to Minikube..." -ForegroundColor Yellow

# Create namespace
kubectl create namespace todo-app --dry-run=client -o yaml | kubectl apply -f -

# Apply secrets
kubectl apply -f ./k8s/secrets.yaml

# Apply configmap
kubectl apply -f ./k8s/configmap.yaml

# Apply deployments and services
kubectl apply -f ./k8s/deployment.yaml

Write-Host "Waiting for deployments to be ready..." -ForegroundColor Yellow
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=120s

Write-Host "✓ Application deployed successfully!" -ForegroundColor Green

# Show deployment status
Write-Host "Deployment status:" -ForegroundColor Yellow
kubectl get pods,services,deployments -n todo-app

# Get frontend service IP
Write-Host "Getting frontend service details..." -ForegroundColor Yellow
kubectl get svc frontend-service -n todo-app

Write-Host ""
Write-Host "===========================================" -ForegroundColor Green
Write-Host "Setup completed successfully!" -ForegroundColor Green
Write-Host "===========================================" -ForegroundColor Green
$frontendUrl = minikube service frontend-service -n todo-app --url
Write-Host "Access the application at: $frontendUrl" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Green