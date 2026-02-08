# Todo Frontend Helm Chart

This chart deploys the frontend application of the Todo Chatbot.

## Configuration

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

## Installing the Chart

To install the chart with the release name `my-frontend`:

```bash
helm install my-frontend .
```

## Upgrading the Chart

To upgrade the chart with the release name `my-frontend`:

```bash
helm upgrade my-frontend . --set image.tag=new-version
```

## Uninstalling the Chart

To uninstall the chart:

```bash
helm uninstall my-frontend
```

## Best Practices

- Always use semantic versioning for chart versions
- Parameterize all configurable values in values.yaml
- Use appropriate resource limits and requests
- Implement health checks with liveness and readiness probes