# Todo Chatbot Helm Charts

This repository contains Helm charts for deploying the Todo Chatbot application, which consists of a frontend and backend component.

## Charts

### todo-frontend

The `todo-frontend` chart deploys the frontend application of the Todo Chatbot.

#### Configuration

The following table lists the configurable parameters of the todo-frontend chart and their default values.

| Parameter                 | Description                                     | Default                |
|---------------------------|-------------------------------------------------|------------------------|
| `replicaCount`            | Number of frontend replicas                     | `2`                    |
| `image.repository`        | Container image repository                      | `todo-frontend`        |
| `image.pullPolicy`        | Container pull policy                           | `IfNotPresent`         |
| `image.tag`               | Container image tag                             | `latest`               |
| `service.type`            | Type of service to create                       | `NodePort`             |
| `service.port`            | Port for the service                            | `3000`                 |
| `service.nodePort`        | NodePort value when service type is NodePort    | `30080`                |
| `resources.limits.cpu`    | CPU resource limits                             | `300m`                 |
| `resources.limits.memory` | Memory resource limits                          | `256Mi`                |
| `resources.requests.cpu`  | CPU resource requests                           | `100m`                 |
| `resources.requests.memory`| Memory resource requests                        | `128Mi`                |

#### Installing the Chart

To install the chart with the release name `my-frontend`:

```bash
helm install my-frontend ./todo-frontend
```

#### Upgrading the Chart

To upgrade the chart with the release name `my-frontend`:

```bash
helm upgrade my-frontend ./todo-frontend --set image.tag=new-version
```

#### Uninstalling the Chart

To uninstall the chart:

```bash
helm uninstall my-frontend
```

### todo-backend

The `todo-backend` chart deploys the backend application of the Todo Chatbot.

#### Configuration

The following table lists the configurable parameters of the todo-backend chart and their default values.

| Parameter                 | Description                                     | Default                |
|---------------------------|-------------------------------------------------|------------------------|
| `replicaCount`            | Number of backend replicas                      | `2`                    |
| `image.repository`        | Container image repository                      | `todo-backend`         |
| `image.pullPolicy`        | Container pull policy                           | `IfNotPresent`         |
| `image.tag`               | Container image tag                             | `latest`               |
| `service.type`            | Type of service to create                       | `ClusterIP`            |
| `service.port`            | Port for the service                            | `8000`                 |
| `resources.limits.cpu`    | CPU resource limits                             | `500m`                 |
| `resources.limits.memory` | Memory resource limits                          | `512Mi`                |
| `resources.requests.cpu`  | CPU resource requests                           | `250m`                 |
| `resources.requests.memory`| Memory resource requests                        | `256Mi`                |

#### Installing the Chart

To install the chart with the release name `my-backend`:

```bash
helm install my-backend ./todo-backend
```

#### Upgrading the Chart

To upgrade the chart with the release name `my-backend`:

```bash
helm upgrade my-backend ./todo-backend --set image.tag=new-version
```

#### Uninstalling the Chart

To uninstall the chart:

```bash
helm uninstall my-backend
```

## Dependencies

The backend chart includes templates for secrets and configmaps that are required for the application to function properly.

## Rollback

In case of issues after an upgrade, you can rollback to a previous version:

```bash
helm rollback my-release <revision-number>
```

You can check the revision history with:

```bash
helm history my-release
```

## Best Practices

- Always use semantic versioning for chart versions
- Parameterize all configurable values in values.yaml
- Use appropriate resource limits and requests
- Implement health checks with liveness and readiness probes
- Use secrets for sensitive information
- Follow security best practices for Kubernetes deployments