"""
T050 - Incident Response Workflow for Pod Failures
This script defines and implements an incident response workflow for pod failures
"""

import os
import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, List
from enum import Enum

from kubernetes import client, config
from kubernetes.client.rest import ApiException
import requests


class IncidentPriority(Enum):
    """Enumeration for incident priorities"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(Enum):
    """Enumeration for incident statuses"""
    DETECTED = "detected"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    REMEDIATING = "remediating"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Incident:
    """Class representing an incident"""
    
    def __init__(self, incident_id: str, title: str, description: str, priority: IncidentPriority, 
                 affected_resources: List[str], detection_time: datetime):
        self.id = incident_id
        self.title = title
        self.description = description
        self.priority = priority
        self.affected_resources = affected_resources
        self.detection_time = detection_time
        self.status = IncidentStatus.DETECTED
        self.acknowledged_time = None
        self.resolution_time = None
        self.assigned_to = None
        self.actions_taken = []
        self.notes = []


class IncidentResponseWorkflow:
    """
    Incident response workflow for pod failures
    """
    
    def __init__(self, namespace: str = "todo-app"):
        # Load Kubernetes configuration
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        self.v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.namespace = namespace
        self.logger = self._setup_logger()
        
        # Incident tracking
        self.active_incidents = {}
        self.resolved_incidents = []
        
        # Notification settings
        self.notification_webhook = os.getenv('NOTIFICATION_WEBHOOK', None)
    
    def _setup_logger(self):
        """Setup logger for the incident response workflow"""
        logger = logging.getLogger('IncidentResponseWorkflow')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def create_incident(self, title: str, description: str, priority: IncidentPriority, 
                       affected_resources: List[str]) -> Incident:
        """
        Create a new incident
        """
        incident_id = f"INC-{int(time.time())}-{len(self.active_incidents)}"
        incident = Incident(
            incident_id=incident_id,
            title=title,
            description=description,
            priority=priority,
            affected_resources=affected_resources,
            detection_time=datetime.now()
        )
        
        self.active_incidents[incident_id] = incident
        self.logger.info(f"Created incident {incident_id}: {title}")
        
        # Notify about the incident
        self._notify_incident(incident)
        
        return incident
    
    def acknowledge_incident(self, incident_id: str, assigned_to: str = None):
        """
        Acknowledge an incident and assign it for investigation
        """
        if incident_id not in self.active_incidents:
            self.logger.error(f"Incident {incident_id} not found")
            return
        
        incident = self.active_incidents[incident_id]
        incident.status = IncidentStatus.ACKNOWLEDGED
        incident.acknowledged_time = datetime.now()
        incident.assigned_to = assigned_to
        
        self.logger.info(f"Acknowledged incident {incident_id}, assigned to {assigned_to}")
        
        # Add action to incident
        incident.actions_taken.append({
            'timestamp': datetime.now(),
            'action': 'acknowledge',
            'performed_by': assigned_to or 'system',
            'description': f'Incident acknowledged and assigned to {assigned_to or "system"}'
        })
    
    def investigate_incident(self, incident_id: str, findings: str):
        """
        Investigate an incident and record findings
        """
        if incident_id not in self.active_incidents:
            self.logger.error(f"Incident {incident_id} not found")
            return
        
        incident = self.active_incidents[incident_id]
        incident.status = IncidentStatus.INVESTIGATING
        
        self.logger.info(f"Investigating incident {incident_id}")
        
        # Add action to incident
        incident.actions_taken.append({
            'timestamp': datetime.now(),
            'action': 'investigate',
            'performed_by': incident.assigned_to or 'system',
            'description': f'Investigation findings: {findings}'
        })
        
        # Add note
        incident.notes.append({
            'timestamp': datetime.now(),
            'author': incident.assigned_to or 'system',
            'note': findings
        })
    
    def remediate_incident(self, incident_id: str, remediation_steps: List[str]):
        """
        Remediate an incident by executing remediation steps
        """
        if incident_id not in self.active_incidents:
            self.logger.error(f"Incident {incident_id} not found")
            return
        
        incident = self.active_incidents[incident_id]
        incident.status = IncidentStatus.REMEDIATING
        
        self.logger.info(f"Remediating incident {incident_id}")
        
        # Execute remediation steps
        for step in remediation_steps:
            self.logger.info(f"Executing remediation step: {step}")
            
            # Execute the remediation step based on its type
            success = self._execute_remediation_step(step, incident.affected_resources)
            
            # Record the action
            incident.actions_taken.append({
                'timestamp': datetime.now(),
                'action': 'remediate',
                'performed_by': incident.assigned_to or 'system',
                'description': f'Remediation step: {step}',
                'success': success
            })
            
            if not success:
                self.logger.error(f"Remediation step failed: {step}")
        
        # Change status to resolved if all steps were successful
        all_successful = all(action.get('success', True) for action in incident.actions_taken 
                             if action['action'] == 'remediate')
        
        if all_successful:
            incident.status = IncidentStatus.RESOLVED
            incident.resolution_time = datetime.now()
            self.logger.info(f"Incident {incident_id} marked as resolved")
            
            # Move to resolved incidents
            resolved_incident = self.active_incidents.pop(incident_id)
            self.resolved_incidents.append(resolved_incident)
            
            # Notify about resolution
            self._notify_resolution(resolved_incident)
    
    def close_incident(self, incident_id: str, resolution_summary: str):
        """
        Close a resolved incident
        """
        # Find in resolved incidents
        incident = next((inc for inc in self.resolved_incidents if inc.id == incident_id), None)
        
        if not incident:
            self.logger.error(f"Resolved incident {incident_id} not found")
            return
        
        incident.status = IncidentStatus.CLOSED
        
        # Add closing note
        incident.notes.append({
            'timestamp': datetime.now(),
            'author': incident.assigned_to or 'system',
            'note': f'Incident closed. Resolution summary: {resolution_summary}'
        })
        
        self.logger.info(f"Incident {incident_id} closed")
    
    def _execute_remediation_step(self, step: str, affected_resources: List[str]) -> bool:
        """
        Execute a specific remediation step
        """
        try:
            if step.startswith("restart_pod"):
                # Extract pod name from step (format: "restart_pod:pod_name")
                if ":" in step:
                    _, pod_name = step.split(":", 1)
                    return self._restart_pod(pod_name)
                else:
                    self.logger.error(f"Invalid restart_pod step format: {step}")
                    return False
            
            elif step.startswith("scale_deployment"):
                # Extract deployment name and replicas (format: "scale_deployment:deployment_name:replicas")
                parts = step.split(":")
                if len(parts) == 3:
                    _, deployment_name, replicas_str = parts
                    replicas = int(replicas_str)
                    return self._scale_deployment(deployment_name, replicas)
                else:
                    self.logger.error(f"Invalid scale_deployment step format: {step}")
                    return False
            
            elif step.startswith("check_logs"):
                # Extract pod name (format: "check_logs:pod_name")
                if ":" in step:
                    _, pod_name = step.split(":", 1)
                    logs = self._get_pod_logs(pod_name)
                    self.logger.info(f"Logs for {pod_name}: {logs[:500]}...")  # Truncate for logging
                    return True
                else:
                    self.logger.error(f"Invalid check_logs step format: {step}")
                    return False
            
            elif step == "cycle_deployment":
                # Cycle deployment for all affected deployments
                success = True
                for resource in affected_resources:
                    if resource.startswith("deployment/"):
                        deployment_name = resource.split("/")[1]
                        if not self._cycle_deployment(deployment_name):
                            success = False
                return success
            
            else:
                self.logger.warning(f"Unknown remediation step: {step}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error executing remediation step {step}: {str(e)}")
            return False
    
    def _restart_pod(self, pod_name: str) -> bool:
        """
        Restart a specific pod by deleting it (let controller recreate)
        """
        try:
            self.v1.delete_namespaced_pod(name=pod_name, namespace=self.namespace)
            self.logger.info(f"Restarted pod {pod_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error restarting pod {pod_name}: {str(e)}")
            return False
    
    def _scale_deployment(self, deployment_name: str, replicas: int) -> bool:
        """
        Scale a deployment to specified number of replicas
        """
        try:
            body = {'spec': {'replicas': replicas}}
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body=body
            )
            self.logger.info(f"Scaled deployment {deployment_name} to {replicas} replicas")
            return True
        except ApiException as e:
            self.logger.error(f"Error scaling deployment {deployment_name}: {str(e)}")
            return False
    
    def _cycle_deployment(self, deployment_name: str) -> bool:
        """
        Cycle a deployment (scale up/down) to restart pods
        """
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
            
            self.logger.info(f"Cycled deployment {deployment_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error cycling deployment {deployment_name}: {str(e)}")
            return False
    
    def _get_pod_logs(self, pod_name: str) -> str:
        """
        Get logs from a specific pod
        """
        try:
            logs = self.v1.read_namespaced_pod_log(
                name=pod_name,
                namespace=self.namespace
            )
            return logs
        except ApiException as e:
            self.logger.error(f"Error getting logs for pod {pod_name}: {str(e)}")
            return ""
    
    def _notify_incident(self, incident: Incident):
        """
        Send notification about a new incident
        """
        message = {
            'text': f"🚨 INCIDENT DETECTED 🚨\n\n"
                   f"*Title:* {incident.title}\n"
                   f"*ID:* {incident.id}\n"
                   f"*Priority:* {incident.priority.value.upper()}\n"
                   f"*Description:* {incident.description}\n"
                   f"*Affected Resources:* {', '.join(incident.affected_resources)}\n"
                   f"*Detected At:* {incident.detection_time.strftime('%Y-%m-%d %H:%M:%S')}"
        }
        
        self._send_notification(message)
    
    def _notify_resolution(self, incident: Incident):
        """
        Send notification about incident resolution
        """
        resolution_time = incident.resolution_time - incident.detection_time
        message = {
            'text': f"✅ INCIDENT RESOLVED ✅\n\n"
                   f"*Title:* {incident.title}\n"
                   f"*ID:* {incident.id}\n"
                   f"*Resolution Time:* {resolution_time}\n"
                   f"*Status:* {incident.status.value.upper()}\n"
                   f"*Actions Taken:* {len(incident.actions_taken)}"
        }
        
        self._send_notification(message)
    
    def _send_notification(self, message: Dict[str, str]):
        """
        Send notification to configured webhook
        """
        if not self.notification_webhook:
            self.logger.info(f"Notification: {message['text']}")
            return
        
        try:
            response = requests.post(
                self.notification_webhook,
                json=message,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code != 200:
                self.logger.error(f"Failed to send notification: {response.text}")
        except Exception as e:
            self.logger.error(f"Error sending notification: {str(e)}")
    
    def get_active_incidents(self) -> List[Dict[str, Any]]:
        """
        Get a list of active incidents
        """
        return [
            {
                'id': incident.id,
                'title': incident.title,
                'description': incident.description,
                'priority': incident.priority.value,
                'status': incident.status.value,
                'detection_time': incident.detection_time.isoformat(),
                'affected_resources': incident.affected_resources,
                'assigned_to': incident.assigned_to
            }
            for incident in self.active_incidents.values()
        ]
    
    def get_resolved_incidents(self) -> List[Dict[str, Any]]:
        """
        Get a list of resolved incidents
        """
        return [
            {
                'id': incident.id,
                'title': incident.title,
                'description': incident.description,
                'priority': incident.priority.value,
                'status': incident.status.value,
                'detection_time': incident.detection_time.isoformat(),
                'resolution_time': incident.resolution_time.isoformat() if incident.resolution_time else None,
                'affected_resources': incident.affected_resources,
                'actions_taken': len(incident.actions_taken),
                'notes': len(incident.notes)
            }
            for incident in self.resolved_incidents
        ]


# Example usage and simulation
def simulate_incident_workflow():
    """
    Simulate an incident response workflow
    """
    workflow = IncidentResponseWorkflow()
    
    # Simulate detection of a pod failure
    print("Simulating pod failure detection...")
    incident = workflow.create_incident(
        title="Backend Pod Crash",
        description="Pod backend-deployment-xyz123 has crashed repeatedly",
        priority=IncidentPriority.HIGH,
        affected_resources=["pod/backend-deployment-xyz123", "deployment/backend-deployment"]
    )
    
    # Acknowledge the incident
    print(f"\nAcknowledging incident {incident.id}...")
    workflow.acknowledge_incident(incident.id, assigned_to="oncall-engineer")
    
    # Investigate the incident
    print(f"\nInvestigating incident {incident.id}...")
    workflow.investigate_incident(
        incident.id,
        "Found that the pod is crashing due to insufficient memory. Application is consuming more memory than allocated."
    )
    
    # Remediate the incident
    print(f"\nRemediating incident {incident.id}...")
    remediation_steps = [
        "check_logs:backend-deployment-xyz123",
        "restart_pod:backend-deployment-xyz123",
        "scale_deployment:backend-deployment:3"
    ]
    workflow.remediate_incident(incident.id, remediation_steps)
    
    # Close the incident
    resolved_incident = workflow.resolved_incidents[-1]  # Get the most recently resolved incident
    print(f"\nClosing incident {resolved_incident.id}...")
    workflow.close_incident(
        resolved_incident.id,
        "Increased memory limits and scaled deployment. Pod is now stable."
    )
    
    # Show incident reports
    print(f"\nActive Incidents: {len(workflow.get_active_incidents())}")
    print(f"Resolved Incidents: {len(workflow.get_resolved_incidents())}")
    
    if workflow.get_resolved_incidents():
        resolved = workflow.get_resolved_incidents()[0]
        print(f"\nResolved Incident Details:")
        print(f"  ID: {resolved['id']}")
        print(f"  Title: {resolved['title']}")
        print(f"  Priority: {resolved['priority']}")
        print(f"  Resolution Time: {resolved['resolution_time']}")


if __name__ == "__main__":
    simulate_incident_workflow()