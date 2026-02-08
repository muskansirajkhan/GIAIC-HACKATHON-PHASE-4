"""
Incident Response Operator for Kubernetes
Handles automated detection and remediation of pod/container/service failures
"""

import os
import json
import logging
import subprocess
import time
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import requests
import yaml

from kubernetes import client, config
from kubernetes.client.rest import ApiException


class IncidentType(Enum):
    """Enumeration for incident types"""
    POD_CRASH = "pod_crash"
    CONTAINER_FAILURE = "container_failure"
    SERVICE_UNAVAILABILITY = "service_unavailability"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    NETWORK_PARTITION = "network_partition"


@dataclass
class Incident:
    """Data class for incidents"""
    id: str
    type: IncidentType
    severity: str
    affected_resources: List[str]
    timestamp: datetime
    description: str
    status: str  # active, resolved, acknowledged
    remediation_steps: List[str]


class IncidentResponseOperator:
    """
    Automated Incident Response Operator for Kubernetes
    Detects, analyzes, and remediates failures in pods, containers, and services
    """

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        
        # Load Kubernetes configuration
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        self.v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.networking_v1 = client.NetworkingV1Api()
        
        self.namespace = self.config.get('cluster_config', {}).get('namespace', 'todo-app')
        self.incidents = []
        self.monitoring_enabled = True
        
        # Setup logging aggregation
        self.setup_logging_aggregation()

    def _setup_logger(self):
        """Setup logger for the incident response operator"""
        logger = logging.getLogger('IncidentResponseOperator')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger

    def _load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Load configuration from file"""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), '..', 'ai-operator', 'config.json')

        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file not found at {config_path}, using defaults")
            return {
                "cluster_config": {
                    "namespace": "todo-app",
                    "context": "",
                    "api_server": ""
                },
                "monitoring": {
                    "enabled": True,
                    "metrics_endpoint": "/metrics",
                    "scrape_interval": 30
                },
                "remediation": {
                    "auto_restart_pods": True,
                    "auto_scale_up": True,
                    "auto_heal_services": True
                }
            }
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing config file: {str(e)}, using defaults")
            return {
                "cluster_config": {
                    "namespace": "todo-app",
                    "context": "",
                    "api_server": ""
                },
                "monitoring": {
                    "enabled": True,
                    "metrics_endpoint": "/metrics",
                    "scrape_interval": 30
                },
                "remediation": {
                    "auto_restart_pods": True,
                    "auto_scale_up": True,
                    "auto_heal_services": True
                }
            }

    def setup_logging_aggregation(self):
        """Set up logging aggregation for cluster components"""
        try:
            # Deploy Fluent Bit for log collection
            fluent_bit_manifest = self._create_fluent_bit_manifest()
            
            # Apply the manifest
            self._apply_k8s_manifest(fluent_bit_manifest)
            
            self.logger.info("Logging aggregation setup completed")
        except Exception as e:
            self.logger.error(f"Error setting up logging aggregation: {str(e)}")

    def _create_fluent_bit_manifest(self) -> str:
        """Create Fluent Bit daemonset manifest for log aggregation"""
        return """
apiVersion: v1
kind: Namespace
metadata:
  name: logging
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: fluent-bit
  namespace: logging
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: fluent-bit-read
rules:
- apiGroups: [""]
  resources:
  - namespaces
  - pods
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: fluent-bit-read
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: fluent-bit-read
subjects:
- kind: ServiceAccount
  name: fluent-bit
  namespace: logging
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluent-bit
  namespace: logging
  labels:
    app: fluent-bit
spec:
  selector:
    matchLabels:
      app: fluent-bit
  template:
    metadata:
      labels:
        app: fluent-bit
    spec:
      serviceAccountName: fluent-bit
      containers:
      - name: fluent-bit
        image: fluent/fluent-bit:latest
        ports:
        - containerPort: 2020
        env:
        - name: FLUENT_ELASTICSEARCH_HOST
          value: "elasticsearch.logging.svc.cluster.local"
        - name: FLUENT_ELASTICSEARCH_PORT
          value: "9200"
        volumeMounts:
        - name: varlog
          mountPath: /var/log
        - name: varlibdockercontainers
          mountPath: /var/lib/docker/containers
          readOnly: true
      terminationGracePeriodSeconds: 10
      volumes:
      - name: varlog
        hostPath:
          path: /var/log
      - name: varlibdockercontainers
        hostPath:
          path: /var/lib/docker/containers
---
apiVersion: v1
kind: Service
metadata:
  name: fluent-bit-metrics
  namespace: logging
  labels:
    app: fluent-bit
spec:
  ports:
  - port: 2020
    protocol: TCP
    targetPort: 2020
    name: metrics
  selector:
    app: fluent-bit
  type: ClusterIP
        """

    def _apply_k8s_manifest(self, manifest: str):
        """Apply Kubernetes manifest using kubectl"""
        try:
            # Write manifest to temporary file
            temp_file = "/tmp/temp_manifest.yaml"
            with open(temp_file, 'w') as f:
                f.write(manifest)
            
            # Apply the manifest
            result = subprocess.run([
                'kubectl', 'apply', '-f', temp_file
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise Exception(f"Failed to apply manifest: {result.stderr}")
                
        except Exception as e:
            self.logger.error(f"Error applying manifest: {str(e)}")
            raise

    def detect_incidents(self) -> List[Incident]:
        """Detect incidents in the cluster"""
        detected_incidents = []
        
        # Check for pod crashes
        pod_incidents = self._detect_pod_crashes()
        detected_incidents.extend(pod_incidents)
        
        # Check for container failures
        container_incidents = self._detect_container_failures()
        detected_incidents.extend(container_incidents)
        
        # Check for service unavailability
        service_incidents = self._detect_service_unavailability()
        detected_incidents.extend(service_incidents)
        
        # Check for resource exhaustion
        resource_incidents = self._detect_resource_exhaustion()
        detected_incidents.extend(resource_incidents)
        
        return detected_incidents

    def _detect_pod_crashes(self) -> List[Incident]:
        """Detect crashed pods"""
        incidents = []
        
        try:
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            for pod in pods.items:
                # Check if pod is in a failed state
                if pod.status.phase == 'Failed':
                    incident = Incident(
                        id=f"pod-failed-{pod.metadata.name}-{int(time.time())}",
                        type=IncidentType.POD_CRASH,
                        severity="high",
                        affected_resources=[f"pod/{pod.metadata.name}"],
                        timestamp=datetime.now(),
                        description=f"Pod {pod.metadata.name} has failed with reason: {getattr(pod.status, 'reason', 'Unknown')}",
                        status="active",
                        remediation_steps=["Restart pod", "Check pod logs", "Verify resource limits"]
                    )
                    incidents.append(incident)
                
                # Check for CrashLoopBackOff
                if pod.status.container_statuses:
                    for container_status in pod.status.container_statuses:
                        if container_status.state.waiting and container_status.state.waiting.reason == "CrashLoopBackOff":
                            incident = Incident(
                                id=f"crashloop-{pod.metadata.name}-{container_status.name}-{int(time.time())}",
                                type=IncidentType.CONTAINER_FAILURE,
                                severity="high",
                                affected_resources=[f"pod/{pod.metadata.name}", f"container/{container_status.name}"],
                                timestamp=datetime.now(),
                                description=f"Container {container_status.name} in pod {pod.metadata.name} is in CrashLoopBackOff state",
                                status="active",
                                remediation_steps=["Restart pod", "Check container logs", "Verify application configuration"]
                            )
                            incidents.append(incident)
                            
        except ApiException as e:
            self.logger.error(f"Error detecting pod crashes: {str(e)}")
        
        return incidents

    def _detect_container_failures(self) -> List[Incident]:
        """Detect container failures"""
        incidents = []
        
        try:
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            for pod in pods.items:
                if pod.status.container_statuses:
                    for container_status in pod.status.container_statuses:
                        # Check for terminated containers
                        if container_status.state.terminated:
                            if container_status.state.terminated.exit_code != 0:
                                incident = Incident(
                                    id=f"container-exited-{pod.metadata.name}-{container_status.name}-{int(time.time())}",
                                    type=IncidentType.CONTAINER_FAILURE,
                                    severity="medium",
                                    affected_resources=[f"pod/{pod.metadata.name}", f"container/{container_status.name}"],
                                    timestamp=datetime.now(),
                                    description=f"Container {container_status.name} in pod {pod.metadata.name} exited with code {container_status.state.terminated.exit_code}",
                                    status="active",
                                    remediation_steps=["Check application logs", "Verify application configuration", "Restart pod"]
                                )
                                incidents.append(incident)
                                
                        # Check for readiness probe failures
                        if container_status.ready is False and container_status.last_state.running:
                            incident = Incident(
                                id=f"container-not-ready-{pod.metadata.name}-{container_status.name}-{int(time.time())}",
                                type=IncidentType.CONTAINER_FAILURE,
                                severity="low",
                                affected_resources=[f"pod/{pod.metadata.name}", f"container/{container_status.name}"],
                                timestamp=datetime.now(),
                                description=f"Container {container_status.name} in pod {pod.metadata.name} is not ready",
                                status="active",
                                remediation_steps=["Check readiness probe", "Verify application startup", "Monitor container logs"]
                            )
                            incidents.append(incident)
                            
        except ApiException as e:
            self.logger.error(f"Error detecting container failures: {str(e)}")
        
        return incidents

    def _detect_service_unavailability(self) -> List[Incident]:
        """Detect service unavailability"""
        incidents = []
        
        try:
            services = self.v1.list_namespaced_service(namespace=self.namespace)
            endpoints = self.v1.list_namespaced_endpoints(namespace=self.namespace)
            
            # Create a mapping of service names to their endpoints
            endpoint_map = {ep.metadata.name: ep for ep in endpoints.items}
            
            for service in services.items:
                service_name = service.metadata.name
                
                # Check if service has corresponding endpoints
                if service_name in endpoint_map:
                    endpoint = endpoint_map[service_name]
                    
                    # Check if service has any ready endpoints
                    if not hasattr(endpoint.subsets, '__iter__') or not endpoint.subsets:
                        incident = Incident(
                            id=f"service-unavailable-{service_name}-{int(time.time())}",
                            type=IncidentType.SERVICE_UNAVAILABILITY,
                            severity="high",
                            affected_resources=[f"service/{service_name}"],
                            timestamp=datetime.now(),
                            description=f"Service {service_name} has no endpoints available",
                            status="active",
                            remediation_steps=["Check deployment status", "Verify pod readiness", "Review service selectors"]
                        )
                        incidents.append(incident)
                    else:
                        # Check if any subsets have ready addresses
                        has_ready_endpoints = any(subset.addresses for subset in endpoint.subsets)
                        if not has_ready_endpoints:
                            incident = Incident(
                                id=f"service-no-ready-endpoints-{service_name}-{int(time.time())}",
                                type=IncidentType.SERVICE_UNAVAILABILITY,
                                severity="high",
                                affected_resources=[f"service/{service_name}"],
                                timestamp=datetime.now(),
                                description=f"Service {service_name} has no ready endpoints",
                                status="active",
                                remediation_steps=["Check pod readiness", "Verify application health checks", "Review deployment configuration"]
                            )
                            incidents.append(incident)
                else:
                    # Service exists but no endpoints - this could be an issue
                    incident = Incident(
                        id=f"service-no-endpoints-{service_name}-{int(time.time())}",
                        type=IncidentType.SERVICE_UNAVAILABILITY,
                        severity="high",
                        affected_resources=[f"service/{service_name}"],
                        timestamp=datetime.now(),
                        description=f"Service {service_name} has no corresponding endpoints",
                        status="active",
                        remediation_steps=["Verify service selector matches pod labels", "Check if pods exist for service"]
                    )
                    incidents.append(incident)
                    
        except ApiException as e:
            self.logger.error(f"Error detecting service unavailability: {str(e)}")
        
        return incidents

    def _detect_resource_exhaustion(self) -> List[Incident]:
        """Detect resource exhaustion"""
        incidents = []
        
        try:
            # Check node resource usage
            nodes = self.v1.list_node()
            
            for node in nodes.items:
                # Check conditions for resource pressure
                for condition in node.status.conditions:
                    if condition.type == "MemoryPressure" and condition.status == "True":
                        incident = Incident(
                            id=f"node-memory-pressure-{node.metadata.name}-{int(time.time())}",
                            type=IncidentType.RESOURCE_EXHAUSTION,
                            severity="high",
                            affected_resources=[f"node/{node.metadata.name}"],
                            timestamp=datetime.now(),
                            description=f"Node {node.metadata.name} experiencing memory pressure",
                            status="active",
                            remediation_steps=["Evict pods from node", "Add more nodes", "Optimize resource requests/limits"]
                        )
                        incidents.append(incident)
                        
                    if condition.type == "DiskPressure" and condition.status == "True":
                        incident = Incident(
                            id=f"node-disk-pressure-{node.metadata.name}-{int(time.time())}",
                            type=IncidentType.RESOURCE_EXHAUSTION,
                            severity="high",
                            affected_resources=[f"node/{node.metadata.name}"],
                            timestamp=datetime.now(),
                            description=f"Node {node.metadata.name} experiencing disk pressure",
                            status="active",
                            remediation_steps=["Clean up disk space", "Evict pods from node", "Add more storage"]
                        )
                        incidents.append(incident)
                        
                    if condition.type == "PIDPressure" and condition.status == "True":
                        incident = Incident(
                            id=f"node-pid-pressure-{node.metadata.name}-{int(time.time())}",
                            type=IncidentType.RESOURCE_EXHAUSTION,
                            severity="medium",
                            affected_resources=[f"node/{node.metadata.name}"],
                            timestamp=datetime.now(),
                            description=f"Node {node.metadata.name} experiencing PID pressure",
                            status="active",
                            remediation_steps=["Investigate process usage", "Evict pods from node"]
                        )
                        incidents.append(incident)
                        
        except ApiException as e:
            self.logger.error(f"Error detecting resource exhaustion: {str(e)}")
        
        return incidents

    def respond_to_incident(self, incident: Incident) -> Dict[str, Any]:
        """Respond to a detected incident with appropriate remediation"""
        self.logger.info(f"Responding to incident: {incident.id} - {incident.description}")
        
        response = {
            'incident_id': incident.id,
            'actions_taken': [],
            'success': True,
            'details': []
        }
        
        try:
            if incident.type == IncidentType.POD_CRASH or incident.type == IncidentType.CONTAINER_FAILURE:
                # For pod/container failures, try to restart the pod
                if self.config.get('remediation', {}).get('auto_restart_pods', True):
                    for resource in incident.affected_resources:
                        if resource.startswith('pod/'):
                            pod_name = resource.split('/')[1]
                            action_result = self._restart_pod(pod_name)
                            response['actions_taken'].append(action_result)
                            response['details'].append(f"Attempted to restart pod {pod_name}")
            
            elif incident.type == IncidentType.SERVICE_UNAVAILABILITY:
                # For service unavailability, check the associated deployment
                if self.config.get('remediation', {}).get('auto_heal_services', True):
                    # Find deployments that might be related to the failed service
                    deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
                    
                    for deployment in deployments.items:
                        # Check if this deployment might be related to the service
                        # This is a simplified check - in practice, you'd need more sophisticated matching
                        for resource in incident.affected_resources:
                            if resource.startswith('service/'):
                                service_name = resource.split('/')[1]
                                # If service name matches deployment name or has similar naming
                                if service_name.replace('-service', '') == deployment.metadata.name.replace('-deployment', ''):
                                    # Scale deployment up and down to restart pods
                                    action_result = self._cycle_deployment(deployment.metadata.name)
                                    response['actions_taken'].append(action_result)
                                    response['details'].append(f"Cycled deployment {deployment.metadata.name} to heal service {service_name}")
            
            elif incident.type == IncidentType.RESOURCE_EXHAUSTION:
                # For resource exhaustion, try to scale up or evict pods
                if self.config.get('remediation', {}).get('auto_scale_up', True):
                    # Try to scale up deployments to distribute load
                    deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
                    
                    for deployment in deployments.items:
                        current_replicas = deployment.spec.replicas
                        max_replicas = self.config.get('scaling_rules', {}).get('max_replicas', {}).get('backend', 10)
                        
                        if current_replicas < max_replicas:
                            # Scale up the deployment
                            action_result = self._scale_deployment(deployment.metadata.name, min(current_replicas + 1, max_replicas))
                            response['actions_taken'].append(action_result)
                            response['details'].append(f"Scaled up deployment {deployment.metadata.name} to distribute load")
            
            # Mark incident as acknowledged after response
            incident.status = "acknowledged"
            
        except Exception as e:
            self.logger.error(f"Error responding to incident {incident.id}: {str(e)}")
            response['success'] = False
            response['error'] = str(e)
        
        return response

    def _restart_pod(self, pod_name: str) -> Dict[str, Any]:
        """Restart a specific pod by deleting it (let controller recreate)"""
        try:
            self.v1.delete_namespaced_pod(name=pod_name, namespace=self.namespace)
            return {
                'action': 'delete_pod',
                'resource': pod_name,
                'status': 'success',
                'message': f'Pod {pod_name} deleted for restart'
            }
        except ApiException as e:
            return {
                'action': 'delete_pod',
                'resource': pod_name,
                'status': 'failed',
                'error': str(e)
            }

    def _scale_deployment(self, deployment_name: str, replicas: int) -> Dict[str, Any]:
        """Scale a deployment to specified number of replicas"""
        try:
            body = {
                'spec': {
                    'replicas': replicas
                }
            }
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body=body
            )
            return {
                'action': 'scale_deployment',
                'resource': deployment_name,
                'status': 'success',
                'message': f'Deployment {deployment_name} scaled to {replicas} replicas'
            }
        except ApiException as e:
            return {
                'action': 'scale_deployment',
                'resource': deployment_name,
                'status': 'failed',
                'error': str(e)
            }

    def _cycle_deployment(self, deployment_name: str) -> Dict[str, Any]:
        """Cycle a deployment (scale up/down) to restart pods"""
        try:
            # Get current replica count
            deployment = self.apps_v1.read_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace
            )
            current_replicas = deployment.spec.replicas
            
            # Temporarily scale up
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body={'spec': {'replicas': current_replicas + 1}}
            )
            
            # Wait a bit
            time.sleep(5)
            
            # Scale back to original
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body={'spec': {'replicas': current_replicas}}
            )
            
            return {
                'action': 'cycle_deployment',
                'resource': deployment_name,
                'status': 'success',
                'message': f'Deployment {deployment_name} cycled to restart pods'
            }
        except ApiException as e:
            return {
                'action': 'cycle_deployment',
                'resource': deployment_name,
                'status': 'failed',
                'error': str(e)
            }

    def continuously_monitor(self, interval: int = 30):
        """Continuously monitor for incidents"""
        if not self.monitoring_enabled:
            self.logger.warning("Monitoring is disabled")
            return

        self.logger.info(f"Starting continuous incident monitoring (interval: {interval}s)")

        try:
            while True:
                # Detect incidents
                incidents = self.detect_incidents()
                
                # Process each incident
                for incident in incidents:
                    if incident.status == "active":
                        # Add to incident list if not already there
                        existing = next((i for i in self.incidents if i.id == incident.id), None)
                        if not existing:
                            self.incidents.append(incident)
                            self.logger.info(f"New incident detected: {incident.id} - {incident.description}")
                            
                            # Respond to the incident
                            response = self.respond_to_incident(incident)
                            
                            if response['success']:
                                self.logger.info(f"Incident {incident.id} response successful: {response['details']}")
                            else:
                                self.logger.error(f"Incident {incident.id} response failed: {response.get('error', 'Unknown error')}")
                
                # Clean up old incidents (mark as resolved if they're no longer active)
                self._cleanup_old_incidents()
                
                # Wait for the specified interval
                time.sleep(interval)

        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error during monitoring: {str(e)}")

    def _cleanup_old_incidents(self):
        """Clean up old incidents that are no longer active"""
        try:
            # Get current pods to check if previously failed pods are now healthy
            current_pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            current_pod_names = [pod.metadata.name for pod in current_pods.items]
            
            for incident in self.incidents:
                if incident.status == "acknowledged":
                    # Check if the affected resources are now healthy
                    resolved = True
                    
                    for resource in incident.affected_resources:
                        if resource.startswith('pod/'):
                            pod_name = resource.split('/')[1]
                            if pod_name in current_pod_names:
                                # Check if pod is now healthy
                                pod = next((p for p in current_pods.items if p.metadata.name == pod_name), None)
                                if pod and pod.status.phase != 'Running':
                                    resolved = False
                                    break
                            else:
                                # Pod no longer exists, consider incident resolved
                                continue
                        elif resource.startswith('container/'):
                            # For now, assume container issues are resolved when pod is healthy
                            continue
                    
                    if resolved:
                        incident.status = "resolved"
                        incident.timestamp = datetime.now()
                        self.logger.info(f"Incident {incident.id} marked as resolved")
                        
        except ApiException as e:
            self.logger.error(f"Error cleaning up old incidents: {str(e)}")

    def get_incident_report(self) -> Dict[str, Any]:
        """Generate an incident report"""
        active_incidents = [i for i in self.incidents if i.status == "active"]
        acknowledged_incidents = [i for i in self.incidents if i.status == "acknowledged"]
        resolved_incidents = [i for i in self.incidents if i.status == "resolved"]
        
        return {
            'summary': {
                'total_incidents': len(self.incidents),
                'active': len(active_incidents),
                'acknowledged': len(acknowledged_incidents),
                'resolved': len(resolved_incidents)
            },
            'incidents': [
                {
                    'id': i.id,
                    'type': i.type.value,
                    'severity': i.severity,
                    'affected_resources': i.affected_resources,
                    'timestamp': i.timestamp.isoformat(),
                    'description': i.description,
                    'status': i.status
                } for i in self.incidents
            ]
        }


# Example usage
if __name__ == "__main__":
    operator = IncidentResponseOperator()
    
    # Run a single incident detection cycle
    print("Running single incident detection cycle...")
    incidents = operator.detect_incidents()
    
    print(f"Detected {len(incidents)} incidents")
    for incident in incidents:
        print(f"  - {incident.id}: {incident.description} (Severity: {incident.severity})")
    
    # Generate incident report
    report = operator.get_incident_report()
    print(f"\nIncident Report Summary:")
    print(f"  Total: {report['summary']['total_incidents']}")
    print(f"  Active: {report['summary']['active']}")
    print(f"  Acknowledged: {report['summary']['acknowledged']}")
    print(f"  Resolved: {report['summary']['resolved']}")