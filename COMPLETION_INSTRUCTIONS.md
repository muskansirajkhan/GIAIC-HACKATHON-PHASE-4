# Instructions for Completing Kubernetes Deployment

## Current Status
Docker service is not running on your system, which prevents building Docker images and starting Minikube with the Docker driver.

## Steps to Complete Deployment

### 1. Start Docker Desktop
- Open Docker Desktop application on your Windows machine
- Wait for it to fully start and show as "running"
- Verify Docker is working by running: `docker --version`

### 2. Build Docker Images
Once Docker is running, execute these commands from the project root:

```bash
# Build backend image
docker build -t todo-backend:latest ./backend-task-api

# Build frontend image
docker build -t todo-frontend:latest ./frontend
```

### 3. Start Minikube
```bash
minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g
```

### 4. Load Images into Minikube
```bash
minikube image load todo-backend:latest
minikube image load todo-frontend:latest
```

### 5. Deploy Application
```bash
# Create namespace
kubectl create namespace todo-app

# Apply configurations
kubectl apply -f ./k8s/secrets.yaml
kubectl apply -f ./k8s/configmap.yaml
kubectl apply -f ./k8s/deployment.yaml

# Wait for deployments to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=120s
```

### 6. Verify Deployments
```bash
# Check all pods
kubectl get pods -n todo-app

# Check services
kubectl get services -n todo-app

# Check deployments
kubectl get deployments -n todo-app
```

### 7. Test Access
```bash
# Get frontend service URL
minikube service frontend-service -n todo-app --url

# Or access via NodePort (should be available at <minikube-ip>:30080)
minikube ip
```

### 8. Test Backend API Endpoints
```bash
# Port forward to access backend locally
kubectl port-forward -n todo-app svc/backend-service 8000:8000

# In another terminal, test the API
curl http://localhost:8000/health
```

## Alternative: Using PowerShell Script
You can also run the provided PowerShell script once Docker is running:
```powershell
.\setup-k8s-env.ps1
```

## Monitoring Setup
After successful deployment, you can set up monitoring:
```bash
kubectl apply -f ./k8s/monitoring-setup.yaml

# Access monitoring tools
minikube service prometheus-service -n monitoring --url
minikube service grafana-service -n monitoring --url
```

## Troubleshooting Tips
- If you encounter permission issues, run PowerShell as Administrator
- Make sure you're running commands from the project root directory
- If Minikube fails to start, try: `minikube delete` followed by `minikube start`
- Check Docker logs if images fail to build