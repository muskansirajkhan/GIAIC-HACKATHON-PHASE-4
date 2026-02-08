# Todo Chatbot - Kubernetes Deployment Guide

## Overview
This document provides a complete guide to deploying the Todo Chatbot application on Kubernetes using Minikube.

## Prerequisites
- Docker Desktop (with Docker Engine running)
- Minikube
- kubectl
- Git

## Environment Setup

### Starting Minikube
```bash
# Start Minikube with Docker driver
minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g

# Verify Minikube status
minikube status
```

### Verify kubectl connection
```bash
kubectl cluster-info
kubectl get nodes
```

## Building Docker Images

### Backend Image
```bash
# Navigate to the project root
cd Todo-Full-Stack-Web-Application

# Build backend image
docker build -t todo-backend:latest ./backend-task-api
```

### Frontend Image
```bash
# Build frontend image
docker build -t todo-frontend:latest ./frontend
```

## Loading Images into Minikube

```bash
# Load images into Minikube's container runtime
minikube image load todo-backend:latest
minikube image load todo-frontend:latest
```

## Deploying the Application

### Create Namespace
```bash
kubectl create namespace todo-app
```

### Apply Configuration
```bash
# Apply secrets
kubectl apply -f ./k8s/secrets.yaml

# Apply configmap
kubectl apply -f ./k8s/configmap.yaml

# Apply main deployment
kubectl apply -f ./k8s/deployment.yaml
```

### Wait for Deployments to be Ready
```bash
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=120s
```

## Verifying the Deployment

### Check Pod Status
```bash
kubectl get pods -n todo-app
```

### Check Services
```bash
kubectl get services -n todo-app
```

### Check Deployments
```bash
kubectl get deployments -n todo-app
```

## Accessing the Application

### Via Minikube Service
```bash
# Get the frontend service URL
minikube service frontend-service -n todo-app --url
```

### Via NodePort
The frontend service is exposed on NodePort 30080. You can access it at:
```
http://<minikube-ip>:30080
```

To get the Minikube IP:
```bash
minikube ip
```

## Monitoring Setup

### Deploy Monitoring Stack
```bash
kubectl apply -f ./k8s/monitoring-setup.yaml
```

### Access Prometheus
```bash
minikube service prometheus-service -n monitoring --url
```

### Access Grafana
```bash
minikube service grafana-service -n monitoring --url
```

## Incident Response System Setup

### Deploy Logging Aggregation
```bash
kubectl apply -f ./incident-response/logging-aggregation.yaml
```

### Verify Logging Components
```bash
kubectl get pods -n logging
kubectl logs -n logging -l app=fluent-bit
```

### Deploy Incident Response Operator
The incident response system can be deployed as a Kubernetes operator. First, install the required Python dependencies:

```bash
pip install -r incident-response/requirements.txt
```

Then run the incident response system:
```bash
python -m incident_response --namespace todo-app
```

Alternatively, you can deploy it as a Kubernetes CronJob or Deployment depending on your requirements.

## Testing the Application

### Frontend Testing
1. Access the frontend via the NodePort URL
2. Verify that the UI loads correctly
3. Test basic functionality

### Backend API Testing
```bash
# Port forward to access backend API locally
kubectl port-forward -n todo-app svc/backend-service 8000:8000

# Then test endpoints via http://localhost:8000
curl http://localhost:8000/health
```

## Scaling Applications

### Scale Frontend
```bash
kubectl scale deployment frontend-deployment -n todo-app --replicas=3
```

### Scale Backend
```bash
kubectl scale deployment backend-deployment -n todo-app --replicas=3
```

## Troubleshooting

### Common Issues

1. **Images not found in Minikube**
   - Ensure you've loaded images with `minikube image load`

2. **Pods stuck in Pending state**
   - Check available resources: `kubectl describe nodes`
   - Verify PVC binding: `kubectl get pvc -n todo-app`

3. **Services not accessible**
   - Check service configuration: `kubectl describe svc <service-name> -n todo-app`
   - Verify NodePort availability

### Useful Commands

- View all resources in todo-app namespace: `kubectl get all -n todo-app`
- View logs for frontend: `kubectl logs -n todo-app -l app=frontend`
- View logs for backend: `kubectl logs -n todo-app -l app=backend`
- Describe a pod: `kubectl describe pod <pod-name> -n todo-app`

## Cleanup

### Remove Application
```bash
kubectl delete namespace todo-app
```

### Remove Monitoring
```bash
kubectl delete namespace monitoring
```

### Stop Minikube
```bash
minikube stop
```

### Delete Minikube Cluster
```bash
minikube delete
```

## Architecture Details

### Frontend (Next.js)
- Deployment: frontend-deployment
- Replicas: 2
- Service: frontend-service (NodePort)
- Port: 3000 (internal), 30080 (NodePort)
- Health checks: Liveness and readiness probes on root path

### Backend (FastAPI)
- Deployment: backend-deployment
- Replicas: 2
- Service: backend-service (ClusterIP)
- Port: 8000
- Health checks: Liveness and readiness probes on /health path

### Database (PostgreSQL)
- Deployment: postgres-deployment
- Replicas: 1
- Service: postgres-service (ClusterIP)
- Port: 5432
- Storage: postgres-pvc (1Gi persistent volume)