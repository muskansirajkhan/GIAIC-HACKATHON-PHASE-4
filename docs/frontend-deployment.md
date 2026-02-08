# Frontend Deployment Documentation

## Overview
This document describes the deployment process for the frontend application of the Todo Chatbot.

## Architecture
- The frontend is a Next.js application
- Runs on port 3000 inside the container
- Communicates with the backend via HTTP requests
- Uses environment variable NEXT_PUBLIC_API_URL to locate the backend service

## Deployment Configuration
- **Deployment Name**: frontend-deployment
- **Namespace**: todo-app
- **Replicas**: 2 (for high availability)
- **Image**: todo-frontend:latest
- **Service Type**: NodePort (accessible externally via NodePort 30080)

## Health Checks
- **Liveness Probe**: GET / endpoint with 30s initial delay, 10s period
- **Readiness Probe**: GET / endpoint with 5s initial delay, 5s period

## Environment Variables
- `NEXT_PUBLIC_API_URL`: Points to the backend service (http://backend-service:8000)

## Networking
- The frontend service is exposed as a NodePort service on port 30080
- Internal communication with backend happens via ClusterIP service

## Scaling
- The deployment is configured with 2 replicas for redundancy
- Can be scaled up or down using kubectl scale command:
  ```
  kubectl scale deployment frontend-deployment -n todo-app --replicas=<number>
  ```

## Troubleshooting
- Check pod status: `kubectl get pods -n todo-app -l app=frontend`
- View logs: `kubectl logs -n todo-app -l app=frontend`
- Describe pod: `kubectl describe pod -n todo-app -l app=frontend`