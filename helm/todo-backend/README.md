# Todo Backend Helm Chart

This chart deploys the backend application of the Todo Chatbot.

## Configuration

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

## Installing the Chart

To install the chart with the release name `my-backend`:

```bash
helm install my-backend .
```

## Upgrading the Chart

To upgrade the chart with the release name `my-backend`:

```bash
helm upgrade my-backend . --set image.tag=new-version
```

## Uninstalling the Chart

To uninstall the chart:

```bash
helm uninstall my-backend
```

## Dependencies

This chart includes templates for secrets and configmaps that are required for the application to function properly.

## Best Practices

- Always use semantic versioning for chart versions
- Parameterize all configurable values in values.yaml
- Use appropriate resource limits and requests
- Implement health checks with liveness and readiness probes
- Use secrets for sensitive information
- Follow security best practices for Kubernetes deployments