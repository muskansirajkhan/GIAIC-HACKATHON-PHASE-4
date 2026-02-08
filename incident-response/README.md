# Incident Response System for Kubernetes

This directory contains the implementation of an automated incident response system for Kubernetes clusters, specifically designed for the Todo application.

## Components

### 1. Logging Aggregation (`logging-aggregation.yaml`)
Sets up centralized logging infrastructure using:
- Elasticsearch for log storage
- Kibana for log visualization
- Fluent Bit for log collection from all nodes

### 2. Failure Detection (`failure_detection.py`)
Automated system that monitors:
- Pod crashes and failures
- Container crash loops (CrashLoopBackOff)
- High restart counts
- Unhealthy containers
- Pending pods timeout
- Scheduling failures

### 3. Incident Response Workflow (`incident_workflow.py`)
Structured workflow for handling incidents with states:
- DETECTED → ACKNOWLEDGED → INVESTIGATING → REMEDIATING → RESOLVED → CLOSED

### 4. Automated Remediation (`automated_remediation.py`)
Automatic remediation for common failure patterns:
- Pod restart for crash loops
- Memory limit increases for OOMKilled
- Deployment scaling for resource exhaustion
- Deployment cycling for unhealthy pods

### 5. Incident Response Operator (`incident_response_operator.py`)
Main orchestrator that combines all components and provides continuous monitoring.

## Setup

### Prerequisites
- Kubernetes cluster with kubectl configured
- Python 3.7+

### Installation
1. Install Python dependencies:
   ```bash
   pip install -r incident-response/requirements.txt
   ```

2. Apply logging aggregation manifests:
   ```bash
   kubectl apply -f incident-response/logging-aggregation.yaml
   ```

3. Verify all components are running:
   ```bash
   kubectl get pods -n logging
   ```

## Usage

### Continuous Monitoring
Run the incident response system continuously:
```bash
python -m incident_response --namespace todo-app --detection-interval 30
```

### Single Check Mode
Perform a single incident detection and remediation cycle:
```bash
python -m incident_response --mode once --namespace todo-app
```

### Testing
Run the test suite to validate the system:
```bash
python incident-response/test_incident_response.py --namespace todo-app
```

### Verification
Verify that no manual hot-fixes were required:
```bash
python incident-response/verify_no_hotfixes.py --namespace todo-app
```

## Configuration

The system uses the same configuration file as the main application: `ai-operator/config.json`

Key configuration options:
- `cluster_config.namespace`: Kubernetes namespace to monitor
- `monitoring.enabled`: Enable/disable monitoring
- `remediation.auto_restart_pods`: Enable automatic pod restarts
- `remediation.auto_scale_up`: Enable automatic scaling
- `remediation.auto_heal_services`: Enable automatic service healing

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────┐
│   Kubernetes    │───▶│ Failure Detection│───▶│ Incident Response   │
│   Cluster       │    │                  │    │ Workflow            │
└─────────────────┘    └──────────────────┘    └─────────────────────┘
                              │                           │
                              ▼                           ▼
                       ┌──────────────────┐    ┌─────────────────────┐
                       │ Automated        │◀───│ Trigger Remediation │
                       │ Remediation      │    │                     │
                       └──────────────────┘    └─────────────────────┘
```

## Monitoring and Alerting

The system provides:
- Real-time incident detection
- Automated notifications
- Detailed incident reports
- Remediation history tracking
- System health metrics

## Security Considerations

- RBAC rules are defined in the logging aggregation manifest
- The system requires appropriate permissions to read/write Kubernetes resources
- Ensure sensitive data is not exposed in logs

## Maintenance

Regular maintenance tasks include:
- Monitoring system logs
- Reviewing incident reports
- Updating remediation rules
- Verifying system effectiveness