# Docker and Kubernetes Setup for Todo Chatbot

This document provides instructions for setting up the Docker and Kubernetes environment for the Todo Chatbot application.

## Prerequisites

Before starting, ensure you have the following installed:

- Docker Desktop (with Docker Engine running)
- Minikube
- kubectl
- Helm
- Git

## Phase 1: Environment Verification

The following tasks need to be completed as part of Phase 1:

### T001: Install Minikube and verify installation
Already completed - verified during prerequisites check.

### T002: Install kubectl and verify connection to Minikube
Already completed - verified during prerequisites check.

### T003: Install Helm and verify installation
Already completed - verified during prerequisites check.

### T004: Start Minikube cluster with sufficient resources
Execute the setup script which will start Minikube with appropriate resources.

### T005: Install kubectl-ai plugin for AI-assisted operations
The setup script will install the kubectl-ai plugin if not already present.

### T006: Verify Docker is running and connected to Minikube
The setup script will verify Docker connectivity.

## Setup Process

### Option 1: Using the Setup Script (Recommended)

Run the appropriate setup script based on your operating system:

#### On Windows (PowerShell):
```powershell
.\setup-k8s-env.ps1
```

#### On Linux/macOS (Bash):
```bash
chmod +x setup-k8s-env.sh
./setup-k8s-env.sh
```

### Option 2: Manual Setup

1. **Verify Docker is running:**
   ```bash
   docker info
   ```

2. **Start Minikube with Docker driver:**
   ```bash
   minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g
   ```

3. **Verify Minikube status:**
   ```bash
   minikube status
   ```

4. **Install kubectl-ai plugin (if not already installed):**
   ```bash
   # For Linux
   curl -LO https://github.com/sozercan/kubectl-ai/releases/latest/download/kubectl-ai_linux_amd64.tar.gz
   tar -xzf kubectl-ai_linux_amd64.tar.gz
   mkdir -p ~/.kube/plugins
   mv kubectl-ai ~/.kube/plugins/
   
   # For macOS
   curl -LO https://github.com/sozercan/kubectl-ai/releases/latest/download/kubectl-ai_darwin_amd64.tar.gz
   tar -xzf kubectl-ai_darwin_amd64.tar.gz
   mkdir -p ~/.kube/plugins
   mv kubectl-ai ~/.kube/plugins/
   
   # For Windows (using PowerShell)
   Invoke-WebRequest -Uri https://github.com/sozercan/kubectl-ai/releases/latest/download/kubectl-ai_windows_amd64.tar.gz -OutFile kubectl-ai_windows_amd64.tar.gz
   tar -xzf kubectl-ai_windows_amd64.tar.gz
   New-Item -ItemType Directory -Force -Path ~/.kube/plugins
   Move-Item kubectl-ai.exe ~/.kube/plugins/
   ```

5. **Build Docker images:**
   ```bash
   # Build backend image
   docker build -t todo-backend:latest ./backend-task-api
   
   # Build frontend image
   docker build -t todo-frontend:latest ./frontend
   ```

6. **Load images into Minikube:**
   ```bash
   minikube image load todo-backend:latest
   minikube image load todo-frontend:latest
   ```

7. **Deploy to Kubernetes:**
   ```bash
   # Create namespace
   kubectl create namespace todo-app
   
   # Apply secrets
   kubectl apply -f ./k8s/secrets.yaml
   
   # Apply configmap
   kubectl apply -f ./k8s/configmap.yaml
   
   # Apply deployments and services
   kubectl apply -f ./k8s/deployment.yaml
   ```

## Kubernetes Resources

The setup creates the following Kubernetes resources:

- Namespace: `todo-app`
- Deployments:
  - `postgres-deployment` (PostgreSQL database)
  - `backend-deployment` (FastAPI backend)
  - `frontend-deployment` (Next.js frontend)
- Services:
  - `postgres-service` (internal database access)
  - `backend-service` (internal backend API)
  - `frontend-service` (external access to the application)
- PersistentVolumeClaim: `postgres-pvc` (for database persistence)
- Secrets: Database credentials and authentication secrets
- ConfigMap: Application configuration

## Accessing the Application

After successful deployment, access the application using:

```bash
minikube service frontend-service -n todo-app --url
```

Or get the service details:
```bash
kubectl get svc frontend-service -n todo-app
```

## Using Helm Charts

Alternatively, you can deploy the application using Helm:

```bash
# Add the PostgreSQL Helm repo (if using external PostgreSQL chart)
helm repo add bitnami https://charts.bitnami.com/bitnami

# Install the todo-chatbot chart
helm install todo-chatbot ./helm/todo-chatbot -n todo-app --create-namespace
```

## Troubleshooting

### Common Issues:

1. **Docker not running:**
   - Make sure Docker Desktop is running
   - Restart Docker if needed

2. **Minikube fails to start:**
   - Stop any existing Minikube clusters: `minikube stop`
   - Delete the existing cluster: `minikube delete`
   - Try starting again

3. **Images not found in Minikube:**
   - Make sure to load images into Minikube: `minikube image load <image-name>`

4. **Pods stuck in Pending state:**
   - Check available resources: `kubectl describe nodes`
   - Verify PVC binding: `kubectl get pvc -n todo-app`

### Useful Commands:

- Check cluster status: `kubectl cluster-info`
- View pods: `kubectl get pods -n todo-app`
- View logs: `kubectl logs <pod-name> -n todo-app`
- Port forward for debugging: `kubectl port-forward -n todo-app svc/backend-service 8000:8000`

## Cleanup

To remove the deployment:

```bash
kubectl delete namespace todo-app
```

To stop Minikube:

```bash
minikube stop
```

To delete the Minikube cluster completely:

```bash
minikube delete
```