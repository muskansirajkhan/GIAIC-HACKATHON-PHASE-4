# Backend Deployment Documentation

## Overview
This document describes the deployment process for the backend application of the Todo Chatbot.

## Architecture
- The backend is a FastAPI application
- Runs on port 8000 inside the container
- Connects to PostgreSQL database for data persistence
- Exposes REST API endpoints for the frontend

## Deployment Configuration
- **Deployment Name**: backend-deployment
- **Namespace**: todo-app
- **Replicas**: 2 (for high availability)
- **Image**: todo-backend:latest
- **Service Type**: ClusterIP (internal access only)

## Health Checks
- **Liveness Probe**: GET /health endpoint with 30s initial delay, 10s period
- **Readiness Probe**: GET /health endpoint with 5s initial delay, 5s period

## Environment Variables
- `DATABASE_URL`: Connection string for PostgreSQL database (from secret)
- `BETTER_AUTH_SECRET`: JWT secret for authentication (from secret)
- `FRONTEND_URL`: URL of the frontend service (http://frontend-service:3000)

## Networking
- The backend service is exposed as a ClusterIP service
- Only accessible internally within the cluster
- Frontend communicates with backend via internal DNS name

## Database Integration
- Uses PostgreSQL database via postgres-service
- Credentials stored in postgres-secret
- Persistent storage via postgres-pvc

## Scaling
- The deployment is configured with 2 replicas for redundancy
- Can be scaled up or down using kubectl scale command:
  ```
  kubectl scale deployment backend-deployment -n todo-app --replicas=<number>
  ```

## Troubleshooting
- Check pod status: `kubectl get pods -n todo-app -l app=backend`
- View logs: `kubectl logs -n todo-app -l app=backend`
- Describe pod: `kubectl describe pod -n todo-app -l app=backend`
- Test API endpoints: `kubectl port-forward -n todo-app svc/backend-service 8000:8000`