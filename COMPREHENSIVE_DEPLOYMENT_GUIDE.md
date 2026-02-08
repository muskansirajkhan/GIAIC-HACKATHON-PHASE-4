# Comprehensive Deployment Guide for Todo Chatbot Application

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Deployment Options](#deployment-options)
5. [Docker Compose Deployment](#docker-compose-deployment)
6. [Kubernetes Deployment](#kubernetes-deployment)
7. [Helm Chart Deployment](#helm-chart-deployment)
8. [Configuration Management](#configuration-management)
9. [Monitoring and Observability](#monitoring-and-observability)
10. [Scaling and Performance](#scaling-and-performance)
11. [Troubleshooting](#troubleshooting)
12. [Maintenance](#maintenance)

## Overview

This document provides a comprehensive guide for deploying the Todo Chatbot application in various environments. The application is a full-stack web application featuring a Next.js frontend, FastAPI backend, PostgreSQL database, and AI-powered conversational agent.

### Application Components
- **Frontend**: Next.js application with AI chat interface
- **Backend**: FastAPI API server with AI agent integration
- **Database**: PostgreSQL for persistent storage
- **AI Agent**: OpenAI Agents SDK for natural language processing
- **MCP Server**: Model Context Protocol server for AI tools
- **Authentication**: JWT-based authentication with Better Auth

## Architecture

### High-Level Architecture
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend      │◄──►│    Backend       │◄──►│   PostgreSQL    │
│   (Next.js)     │    │   (FastAPI)      │    │   (Database)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              ▲
                              │
                       ┌──────────────────┐
                       │   AI Agent       │
                       │   (OpenAI SDK)   │
                       └──────────────────┘
                              ▲
                              │
                       ┌──────────────────┐
                       │   MCP Server     │
                       │   (Tools)        │
                       └──────────────────┘
```

### Technology Stack
- **Frontend**: Next.js 16+, React 19+, Tailwind CSS, OpenAI ChatKit
- **Backend**: Python 3.11+, FastAPI, SQLModel, Pydantic
- **Database**: PostgreSQL 15+
- **AI Framework**: OpenAI Agents SDK
- **MCP Server**: Official MCP SDK
- **Containerization**: Docker, Docker Compose
- **Orchestration**: Kubernetes, Helm
- **Authentication**: Better Auth (JWT)

## Prerequisites

### System Requirements
- **Operating System**: Linux, macOS, or Windows 10/11
- **RAM**: Minimum 8GB (16GB recommended)
- **Disk Space**: 10GB free space
- **CPU**: Multi-core processor

### Software Dependencies
- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher
- **Kubernetes CLI (kubectl)**: Latest stable version
- **Helm**: Version 3.0 or higher
- **Minikube**: Latest stable version (for local Kubernetes)
- **Git**: Version 2.0 or higher

### Cloud Provider Requirements (for production)
- **Kubernetes Cluster**: AWS EKS, Azure AKS, or Google GKE
- **Container Registry**: Docker Hub, AWS ECR, Azure ACR, or Google GCR
- **Load Balancer**: For external traffic routing
- **Persistent Storage**: For database persistence

## Deployment Options

### Option 1: Local Development (Docker Compose)
Best for development and testing. Runs all services locally.

### Option 2: Local Kubernetes (Minikube)
Best for testing Kubernetes configurations locally.

### Option 3: Production Kubernetes
Recommended for production environments with cloud providers.

## Docker Compose Deployment

### Step 1: Clone Repository
```bash
git clone https://github.com/your-org/Todo-Full-Stack-Web-Application.git
cd Todo-Full-Stack-Web-Application
```

### Step 2: Configure Environment Variables
Copy the example environment file and update with your values:

```bash
# Copy environment files
cp .env.example .env
cp backend-task-api/.env.example backend-task-api/.env
cp frontend/.env.local.example frontend/.env.local

# Update environment variables as needed
```

### Step 3: Build and Start Services
```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up --build -d
```

### Step 4: Verify Deployment
```bash
# Check running containers
docker-compose ps

# View logs
docker-compose logs -f

# Access the application
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
# Database: localhost:5432
```

### Step 5: Initialize Database
```bash
# Execute database initialization commands if needed
docker-compose exec backend python -c "from src.core.database import engine, create_db_and_tables; create_db_and_tables()"
```

## Kubernetes Deployment

### Step 1: Start Minikube (Local) or Connect to Cluster (Production)
```bash
# For local development with Minikube
minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g

# For production, configure kubectl to connect to your cluster
# (Instructions vary by cloud provider)
```

### Step 2: Build and Load Docker Images
```bash
# Build backend image
docker build -t todo-backend:latest ./backend-task-api

# Build frontend image
docker build -t todo-frontend:latest ./frontend

# Load images into Minikube (skip this step for production clusters)
minikube image load todo-backend:latest
minikube image load todo-frontend:latest
```

### Step 3: Create Namespace
```bash
kubectl create namespace todo-app
```

### Step 4: Configure Secrets and ConfigMaps
```bash
# Create secrets from environment variables
kubectl create secret generic todo-secrets \
  --from-literal=database_url="postgresql://postgres:password@postgres-service:5432/todo_app" \
  --from-literal=jwt_secret_key="your-super-secret-jwt-key" \
  --from-literal=openai_api_key="your-openai-api-key" \
  --namespace=todo-app

# Create configmap for non-sensitive configuration
kubectl create configmap todo-config \
  --from-literal=frontend_url="http://localhost:3000" \
  --from-literal=backend_url="http://backend-service:8000" \
  --namespace=todo-app
```

### Step 5: Deploy Application
```bash
# Apply all Kubernetes manifests
kubectl apply -f ./k8s/secrets.yaml -n todo-app
kubectl apply -f ./k8s/configmap.yaml -n todo-app
kubectl apply -f ./k8s/deployment.yaml -n todo-app
```

### Step 6: Wait for Deployments to be Ready
```bash
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=120s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=120s
```

### Step 7: Verify Deployment
```bash
# Check all resources
kubectl get all -n todo-app

# Check logs
kubectl logs -n todo-app -l app=backend
kubectl logs -n todo-app -l app=frontend
kubectl logs -n todo-app -l app=postgres
```

### Step 8: Access Application
```bash
# Get frontend service URL (Minikube)
minikube service frontend-service -n todo-app --url

# Or access via NodePort
minikube ip
# Then access http://<minikube-ip>:30080
```

## Helm Chart Deployment

### Step 1: Add Custom Values File
Create a `values-production.yaml` file with your custom configurations:

```yaml
# values-production.yaml
backend:
  image:
    repository: your-registry/todo-backend
    tag: latest
    pullPolicy: Always
  replicaCount: 3
  service:
    type: ClusterIP
    port: 8000
  resources:
    requests:
      cpu: "150m"
      memory: "200Mi"
    limits:
      cpu: "300m"
      memory: "350Mi"
  env:
    - name: DATABASE_URL
      valueFrom:
        secretKeyRef:
          name: todo-secrets
          key: database_url
    - name: JWT_SECRET_KEY
      valueFrom:
        secretKeyRef:
          name: todo-secrets
          key: jwt_secret_key

frontend:
  image:
    repository: your-registry/todo-frontend
    tag: latest
    pullPolicy: Always
  replicaCount: 3
  service:
    type: LoadBalancer
    port: 3000
    nodePort: 30080
  resources:
    requests:
      cpu: "60m"
      memory: "100Mi"
    limits:
      cpu: "150m"
      memory: "180Mi"
  env:
    - name: NEXT_PUBLIC_API_URL
      value: "http://backend-service:8000"

database:
  enabled: true
  image:
    registry: docker.io
    repository: postgres
    tag: "15"
  auth:
    postgresPassword: "password"
    database: "todo_app"
  primary:
    persistence:
      enabled: true
      size: 5Gi
    resources:
      requests:
        cpu: "80m"
        memory: "220Mi"
      limits:
        cpu: "200m"
        memory: "400Mi"
```

### Step 2: Install Helm Charts
```bash
# Add the Helm repository (if hosted)
# helm repo add todo-app https://your-repo/charts

# Or install from local charts
helm install todo-backend ./helm/todo-backend -f values-production.yaml --namespace todo-app --create-namespace
helm install todo-frontend ./helm/todo-frontend -f values-production.yaml --namespace todo-app
```

### Step 3: Upgrade Deployments
```bash
# To upgrade with new values
helm upgrade todo-backend ./helm/todo-backend -f values-production.yaml --namespace todo-app
helm upgrade todo-frontend ./helm/todo-frontend -f values-production.yaml --namespace todo-app
```

### Step 4: Verify Helm Deployment
```bash
# Check Helm releases
helm list -n todo-app

# Check status of specific release
helm status todo-backend -n todo-app

# Get Kubernetes resources
kubectl get all -n todo-app
```

## Configuration Management

### Environment Variables

#### Backend Environment Variables
```bash
# Database configuration
DATABASE_URL=postgresql://username:password@host:port/database

# Authentication
JWT_SECRET_KEY=your-super-secret-jwt-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# External services
OPENAI_API_KEY=your-openai-api-key
MCP_SERVER_URL=http://mcp-server:8000

# Application settings
ENVIRONMENT=production
LOG_LEVEL=INFO
</details>
```

#### Frontend Environment Variables
```bash
# API configuration
NEXT_PUBLIC_API_URL=http://backend-service:8000
NEXT_PUBLIC_WEBSOCKET_URL=ws://backend-service:8000/ws

# Authentication
NEXT_PUBLIC_JWT_SECRET_KEY=your-super-secret-jwt-key

# Application settings
NEXT_PUBLIC_APP_NAME=Todo Chatbot
NEXT_PUBLIC_LOG_LEVEL=info
```

### Secrets Management

For production deployments, use Kubernetes secrets to store sensitive information:

```bash
# Create secrets from files
kubectl create secret generic todo-secrets \
  --from-env-file=.env.secrets \
  --namespace=todo-app

# Or create individual secrets
kubectl create secret generic todo-secrets \
  --from-literal=database_url="postgresql://..." \
  --from-literal=jwt_secret_key="..." \
  --from-literal=openai_api_key="..." \
  --namespace=todo-app
```

## Monitoring and Observability

### Step 1: Deploy Monitoring Stack
```bash
kubectl apply -f ./k8s/monitoring-setup.yaml
```

### Step 2: Access Monitoring Tools
```bash
# Access Prometheus
minikube service prometheus-service -n monitoring --url

# Access Grafana
minikube service grafana-service -n monitoring --url
# Default credentials: admin/admin
```

### Step 3: Set Up Logging Aggregation
```bash
kubectl apply -f ./incident-response/logging-aggregation.yaml
```

### Step 4: Configure Alerts
Create alert rules in Prometheus for common issues:

```yaml
# prometheus-alerts.yaml
groups:
- name: todo-app.rules
  rules:
  - alert: BackendHighErrorRate
    expr: rate(http_requests_total{job="backend", status=~"5.."}[5m]) > 0.05
    for: 2m
    labels:
      severity: critical
    annotations:
      summary: "High error rate on backend service"
      description: "More than 5% of requests to backend are failing"

  - alert: BackendHighLatency
    expr: histogram_quantile(0.95, http_request_duration_seconds_bucket{job="backend"}) > 2
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High latency on backend service"
      description: "95th percentile of requests to backend taking more than 2 seconds"

  - alert: PodCrashLooping
    expr: rate(kube_pod_container_status_restarts_total[15m]) > 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Pod is crash looping"
      description: "Pod {{ $labels.pod }} is restarting frequently"
```

## Scaling and Performance

### Horizontal Pod Autoscaling (HPA)

Deploy HPAs to automatically scale based on resource utilization:

```bash
# Deploy backend HPA
kubectl apply -f - <<EOF
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: todo-app
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend-deployment
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
EOF

# Deploy frontend HPA
kubectl apply -f - <<EOF
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: frontend-hpa
  namespace: todo-app
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: frontend-deployment
  minReplicas: 2
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
EOF
```

### Vertical Pod Autoscaling (VPA)

For automatic resource recommendation and adjustment:

```bash
# Deploy VPA if available in your cluster
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/download/vpa-v0.14.0/vpa-v0.14.0.yaml

# Create VPA recommendations
kubectl apply -f - <<EOF
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: backend-vpa
  namespace: todo-app
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend-deployment
  updatePolicy:
    updateMode: "Off"  # Set to "Auto" for automatic updates
EOF
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Pods Stuck in Pending State
**Symptoms**: Pods show status "Pending"
**Causes**: 
- Insufficient resources
- Unschedulable due to node selectors or affinity rules
- Pending PVC binding

**Solutions**:
```bash
# Check node resources
kubectl describe nodes

# Check pod events
kubectl describe pod <pod-name> -n todo-app

# Check PVC status
kubectl get pvc -n todo-app
```

#### 2. Service Not Accessible
**Symptoms**: Cannot access application via service URL
**Causes**:
- Incorrect service configuration
- Network policies blocking traffic
- Ingress misconfiguration

**Solutions**:
```bash
# Check service configuration
kubectl describe svc <service-name> -n todo-app

# Check endpoints
kubectl get endpoints <service-name> -n todo-app

# Test connectivity from inside cluster
kubectl run debug --image=curlimages/curl -it --rm -- curl http://backend-service:8000/health
```

#### 3. Database Connection Failures
**Symptoms**: Backend logs show database connection errors
**Causes**:
- Incorrect database URL
- Database not ready
- Network connectivity issues

**Solutions**:
```bash
# Check database pod status
kubectl get pods -l app=postgres -n todo-app

# Check database logs
kubectl logs -l app=postgres -n todo-app

# Test database connectivity
kubectl run pg-client --image=postgres:15 -it --rm -- psql -h postgres-service -U postgres -d todo_app
```

#### 4. Authentication Failures
**Symptoms**: Users unable to log in or access protected resources
**Causes**:
- Incorrect JWT secret
- Expired tokens
- Misconfigured authentication middleware

**Solutions**:
```bash
# Verify secrets
kubectl get secrets todo-secrets -n todo-app -o yaml

# Check backend logs for authentication errors
kubectl logs -l app=backend -n todo-app | grep -i auth
```

### Diagnostic Commands

```bash
# General cluster status
kubectl cluster-info
kubectl get nodes
kubectl top nodes

# Application-specific diagnostics
kubectl get all -n todo-app
kubectl get events -n todo-app --sort-by='.lastTimestamp'
kubectl top pods -n todo-app

# Detailed resource information
kubectl describe deployment backend-deployment -n todo-app
kubectl describe service backend-service -n todo-app
kubectl describe ingress todo-ingress -n todo-app  # if using ingress

# Log aggregation
kubectl logs -n todo-app -l app=backend --tail=100
kubectl logs -n todo-app -l app=frontend --tail=100
kubectl logs -n todo-app -l app=postgres --tail=100
```

## Maintenance

### Regular Maintenance Tasks

#### 1. Backup Procedures
```bash
# Backup database
kubectl exec -it $(kubectl get pods -l app=postgres -n todo-app -o jsonpath='{.items[0].metadata.name}') -n todo-app -- pg_dump -U postgres todo_app > backup.sql

# Backup application configurations
kubectl get all -n todo-app -o yaml > app-backup.yaml
```

#### 2. Update Procedures
```bash
# Update application images
kubectl set image deployment/backend-deployment backend=todo-backend:new-tag -n todo-app
kubectl set image deployment/frontend-deployment frontend=todo-frontend:new-tag -n todo-app

# Rollback if needed
kubectl rollout undo deployment/backend-deployment -n todo-app
kubectl rollout undo deployment/frontend-deployment -n todo-app
```

#### 3. Security Updates
- Regularly update base images
- Apply security patches to dependencies
- Rotate secrets periodically
- Review and update RBAC policies

#### 4. Performance Monitoring
- Monitor resource utilization regularly
- Analyze slow queries in the database
- Review application logs for errors
- Track user experience metrics

### Clean Up Procedures

```bash
# Remove application
kubectl delete namespace todo-app

# Remove monitoring stack
kubectl delete namespace monitoring

# Stop Minikube
minikube stop

# Delete Minikube cluster (to free resources)
minikube delete
```

## Conclusion

This comprehensive deployment guide covers all aspects of deploying the Todo Chatbot application in various environments. Following these procedures will ensure a robust, scalable, and maintainable deployment. Remember to adapt the configurations to your specific infrastructure requirements and security policies.