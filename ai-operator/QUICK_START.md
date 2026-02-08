# Quick Start Guide: AI Operator for Todo Chatbot

## Prerequisites

- Kubernetes cluster (Minikube, Kind, or cloud-based)
- kubectl installed and configured
- Todo Chatbot application deployed in the `todo-app` namespace

## Setup

1. Install required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
   
   Or if no requirements file exists:
   ```bash
   pip install requests
   ```

2. Ensure your kubectl is configured to connect to your cluster:
   ```bash
   kubectl cluster-info
   kubectl get nodes
   ```

3. Verify the Todo Chatbot application is running:
   ```bash
   kubectl get pods -n todo-app
   ```

## Basic Usage

### 1. Using the CLI

Run a single command:
```bash
python cli.py "scale frontend-deployment to 5 replicas"
```

Enter interactive mode:
```bash
python cli.py --interactive
```

In interactive mode, you can enter commands like:
```
> scale backend-deployment to 3 replicas
> get pods
> show logs of frontend-deployment
> quit
```

### 2. Using the Python API

```python
from ai-operator.operator import AIDevOpsOperator

# Initialize the operator
operator = AIDevOpsOperator()

# Scale frontend deployment
result = operator.scale_frontend(4)
print(result)

# Scale backend deployment
result = operator.scale_backend(3)
print(result)

# Process natural language command
result = operator.process_natural_language_command("increase frontend by +2")
print(result)
```

### 3. Running Health Checks

```python
from ai-operator.health_monitor import AIHealthMonitor

monitor = AIHealthMonitor()
report = monitor.run_health_check()

print(f"Cluster Status: {report.cluster_status.value}")
print(f"Issues: {len(report.issues)}")
print(f"Recommendations: {len(report.recommendations)}")
```

### 4. Getting AI Recommendations

```python
from ai-operator.optimization_advisor import AIOptimizationAdvisor

advisor = AIOptimizationAdvisor()
recommendations = advisor.analyze_and_recommend()

for rec in recommendations:
    print(f"- {rec.title}: {rec.description}")
```

## Common Commands

### Scaling Commands
- `scale frontend-deployment to 5 replicas`
- `scale backend-deployment to 3 replicas`
- `set frontend-deployment replicas to 4`
- `increase backend-deployment by +2`
- `decrease frontend-deployment by -1`

### Information Commands
- `get pods`
- `get deployments`
- `show logs of backend-deployment`
- `get nodes`

### Management Commands
- `restart deployment frontend-deployment`
- `rollout restart deployment backend-deployment`

## Configuration

Edit `config.json` to customize the operator behavior:

```json
{
  "cluster_config": {
    "namespace": "todo-app",
    "context": "",
    "api_server": ""
  },
  "scaling_rules": {
    "cpu_threshold_high": 80,
    "cpu_threshold_low": 30,
    "memory_threshold_high": 85,
    "memory_threshold_low": 25,
    "min_replicas": {
      "frontend": 1,
      "backend": 1
    },
    "max_replicas": {
      "frontend": 10,
      "backend": 10
    }
  }
}
```

## Monitoring and Logging

### View Recent Actions

```python
from ai-operator.action_logger import AIActionLogger

logger = AIActionLogger()
recent_logs = logger.get_recent_logs(hours=1)
for log in recent_logs:
    print(log)
```

### Generate Audit Report

```python
audit_report = logger.generate_audit_report()
print(audit_report)
```

## Troubleshooting

### If kubectl commands fail:
1. Verify kubectl is installed: `kubectl version`
2. Check cluster connectivity: `kubectl cluster-info`
3. Ensure proper RBAC permissions

### If commands aren't recognized:
1. Check the command syntax
2. Verify the resource names match your deployment
3. Look at the logs for error details

### For debugging:
1. Enable verbose logging in the configuration
2. Check the log files in the `logs` directory
3. Test commands manually with kubectl first