#!/bin/bash
# Setup script for Todo Chatbot Docker and Kubernetes environment

set -e  # Exit immediately if a command exits with a non-zero status

echo "==========================================="
echo "Todo Chatbot - Docker & Kubernetes Setup"
echo "==========================================="

# Check if Docker is running
echo "Checking if Docker is running..."
if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker is not running. Please start Docker Desktop and try again."
    exit 1
else
    echo "✓ Docker is running"
fi

# Check if Minikube is installed
echo "Checking if Minikube is installed..."
if ! command -v minikube &> /dev/null; then
    echo "ERROR: Minikube is not installed. Please install Minikube first."
    exit 1
else
    echo "✓ Minikube is installed"
    minikube version
fi

# Check if kubectl is installed
echo "Checking if kubectl is installed..."
if ! command -v kubectl &> /dev/null; then
    echo "ERROR: kubectl is not installed. Please install kubectl first."
    exit 1
else
    echo "✓ kubectl is installed"
    kubectl version --client
fi

# Check if Helm is installed
echo "Checking if Helm is installed..."
if ! command -v helm &> /dev/null; then
    echo "ERROR: Helm is not installed. Please install Helm first."
    exit 1
else
    echo "✓ Helm is installed"
    helm version --short
fi

# Start Minikube cluster with Docker driver and sufficient resources
echo "Starting Minikube cluster with Docker driver..."
minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g

# Verify Minikube cluster is running
echo "Verifying Minikube cluster status..."
minikube status

# Enable ingress addon for routing
echo "Enabling ingress addon..."
minikube addons enable ingress

# Verify kubectl can connect to the cluster
echo "Verifying kubectl connection to Minikube..."
kubectl cluster-info

# Check if kubectl-ai plugin is installed
echo "Checking if kubectl-ai plugin is installed..."
if ! kubectl ai version &> /dev/null; then
    echo "Installing kubectl-ai plugin..."
    # Install kubectl-ai plugin
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS_TYPE="linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS_TYPE="darwin"
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
        OS_TYPE="windows"
    else
        echo "Unsupported OS for kubectl-ai installation"
        exit 1
    fi
    
    ARCH=$(uname -m)
    if [[ "$ARCH" == "x86_64" ]]; then
        ARCH="amd64"
    elif [[ "$ARCH" == "aarch64" ]]; then
        ARCH="arm64"
    fi
    
    PLUGIN_NAME="kubectl-ai"
    DOWNLOAD_URL="https://github.com/sozercan/kubectl-ai/releases/latest/download/${PLUGIN_NAME}_${OS_TYPE}_${ARCH}.tar.gz"
    
    echo "Downloading kubectl-ai from: $DOWNLOAD_URL"
    curl -L "$DOWNLOAD_URL" -o "${PLUGIN_NAME}.tar.gz"
    tar -xzf "${PLUGIN_NAME}.tar.gz"
    
    # Determine kubectl plugins directory
    KUBECTL_PLUGINS_DIR="${HOME}/.kube/plugins"
    mkdir -p "$KUBECTL_PLUGINS_DIR"
    
    # Move the plugin to the plugins directory
    mv "$PLUGIN_NAME" "$KUBECTL_PLUGINS_DIR/"
    
    # Clean up
    rm "${PLUGIN_NAME}.tar.gz"
    
    echo "✓ kubectl-ai plugin installed successfully"
else
    echo "✓ kubectl-ai plugin is already installed"
    kubectl ai version
fi

# Build Docker images for the application
echo "Building Docker images for the application..."
cd ../..

# Build backend image
echo "Building backend image..."
docker build -t todo-backend:latest ./backend-task-api

# Build frontend image
echo "Building frontend image..."
docker build -t todo-frontend:latest ./frontend

echo "✓ Docker images built successfully"

# Load images into Minikube
echo "Loading images into Minikube..."
minikube image load todo-backend:latest
minikube image load todo-frontend:latest

echo "✓ Images loaded into Minikube"

# Deploy the application using kubectl
echo "Deploying application to Minikube..."

# Create namespace
kubectl create namespace todo-app --dry-run=client -o yaml | kubectl apply -f -

# Apply secrets
kubectl apply -f ./k8s/secrets.yaml

# Apply configmap
kubectl apply -f ./k8s/configmap.yaml

# Apply deployments and services
kubectl apply -f ./k8s/deployment.yaml

echo "Waiting for deployments to be ready..."
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=120s

echo "✓ Application deployed successfully!"

# Show deployment status
echo "Deployment status:"
kubectl get pods,services,deployments -n todo-app

# Get frontend service IP
echo "Getting frontend service details..."
kubectl get svc frontend-service -n todo-app

echo ""
echo "==========================================="
echo "Setup completed successfully!"
echo "==========================================="
echo "Access the application at: $(minikube service frontend-service -n todo-app --url)"
echo "==========================================="