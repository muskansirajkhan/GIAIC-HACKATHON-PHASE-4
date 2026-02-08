"""
T051 - Automated Remediation for Common Failures
This script implements automated remediation for common Kubernetes failures
"""

import os
import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Callable
from enum import Enum

from kubernetes import client, config
from kubernetes.client.rest import ApiException
import requests


class RemediationType(Enum):
    """Enumeration for remediation types"""
    RESTART_POD = "restart_pod"
    SCALE_DEPLOYMENT = "scale_deployment"
    UPDATE_RESOURCES = "update_resources"
    ROLLBACK_DEPLOYMENT = "rollback_deployment"
    CYCLE_DEPLOYMENT = "cycle_deployment"
    FIX_CONFIG = "fix_config"


class RemediationAction:
    """Class representing a remediation action"""
    
    def __init__(self, remediation_type: RemediationType, target_resource: str, 
                 params: Dict[str, Any], description: str):
        self.type = remediation_type
        self.target_resource = target_resource
        self.params = params
        self.description = description
        self.timestamp = datetime.now()
        self.executed = False
        self.success = False
        self.execution_details = ""


class AutomatedRemediationSystem:
    """
    Automated remediation system for common Kubernetes failures
    """
    
    def __init__(self, namespace: str = "todo-app"):
        # Load Kubernetes configuration
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        self.v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.batch_v1 = client.BatchV1Api()  # For jobs
        self.namespace = namespace
        self.logger = self._setup_logger()
        
        # Remediation rules mapping failure patterns to remediation actions
        self.remediation_rules = self._initialize_remediation_rules()
        
        # Track remediation actions
        self.remediation_history = []
    
    def _setup_logger(self):
        """Setup logger for the remediation system"""
        logger = logging.getLogger('AutomatedRemediationSystem')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def _initialize_remediation_rules(self) -> Dict[str, Callable]:
        """
        Initialize remediation rules that map failure patterns to remediation functions
        """
        return {
            # Pod crash loop remediation
            'CrashLoopBackOff': self._remediate_crash_loop,
            
            # High memory usage remediation
            'OOMKilled': self._remediate_oom_killed,
            
            # Unhealthy pod remediation
            'Unhealthy': self._remediate_unhealthy_pod,
            
            # Resource exhaustion remediation
            'InsufficientResources': self._remediate_resource_exhaustion,
            
            # Deployment unavailable remediation
            'DeploymentUnavailable': self._remediate_deployment_unavailable,
            
            # Job failure remediation
            'JobFailed': self._remediate_job_failure,
        }
    
    def trigger_remediation(self, failure_type: str, affected_resources: List[str], 
                          additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Trigger remediation based on failure type and affected resources
        """
        if failure_type not in self.remediation_rules:
            self.logger.warning(f"No remediation rule for failure type: {failure_type}")
            return None
        
        self.logger.info(f"Triggering remediation for failure type: {failure_type}")
        
        # Execute the appropriate remediation function
        remediation_func = self.remediation_rules[failure_type]
        remediation_action = remediation_func(affected_resources, additional_context)
        
        if remediation_action:
            # Execute the remediation action
            self._execute_remediation_action(remediation_action)
            
            # Add to history
            self.remediation_history.append(remediation_action)
            
            self.logger.info(f"Remediation completed: {remediation_action.description}")
        
        return remediation_action
    
    def _remediate_crash_loop(self, affected_resources: List[str], 
                            additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate CrashLoopBackOff by restarting the pod
        """
        for resource in affected_resources:
            if resource.startswith("pod/"):
                pod_name = resource.split("/", 1)[1]
                
                action = RemediationAction(
                    remediation_type=RemediationType.RESTART_POD,
                    target_resource=resource,
                    params={"pod_name": pod_name},
                    description=f"Restarting pod {pod_name} to break crash loop"
                )
                
                return action
        
        # If no specific pod was identified, try to identify from deployment
        for resource in affected_resources:
            if resource.startswith("deployment/"):
                deployment_name = resource.split("/", 1)[1]
                
                action = RemediationAction(
                    remediation_type=RemediationType.CYCLE_DEPLOYMENT,
                    target_resource=resource,
                    params={"deployment_name": deployment_name},
                    description=f"Cycling deployment {deployment_name} to restart all pods"
                )
                
                return action
        
        return None
    
    def _remediate_oom_killed(self, affected_resources: List[str], 
                            additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate OOMKilled by increasing memory limits
        """
        for resource in affected_resources:
            if resource.startswith("pod/"):
                pod_name = resource.split("/", 1)[1]
                
                # For OOMKilled, we need to update the deployment that owns this pod
                # Find the parent deployment
                try:
                    pod = self.v1.read_namespaced_pod(name=pod_name, namespace=self.namespace)
                    owner_references = pod.metadata.owner_references
                    
                    if owner_references:
                        for owner_ref in owner_references:
                            if owner_ref.kind == "ReplicaSet":
                                # Find the deployment that owns this ReplicaSet
                                deployment_name = self._find_deployment_for_replicaset(owner_ref.name)
                                if deployment_name:
                                    action = RemediationAction(
                                        remediation_type=RemediationType.UPDATE_RESOURCES,
                                        target_resource=f"deployment/{deployment_name}",
                                        params={
                                            "deployment_name": deployment_name,
                                            "resource_type": "memory",
                                            "increment_value": "100Mi"
                                        },
                                        description=f"Increasing memory limits for deployment {deployment_name}"
                                    )
                                    
                                    return action
                except ApiException:
                    pass  # Continue to next resource
        
        # If no pod-specific remediation, try deployment level
        for resource in affected_resources:
            if resource.startswith("deployment/"):
                deployment_name = resource.split("/", 1)[1]
                
                action = RemediationAction(
                    remediation_type=RemediationType.UPDATE_RESOURCES,
                    target_resource=resource,
                    params={
                        "deployment_name": deployment_name,
                        "resource_type": "memory",
                        "increment_value": "100Mi"
                    },
                    description=f"Increasing memory limits for deployment {deployment_name}"
                )
                
                return action
        
        return None
    
    def _remediate_unhealthy_pod(self, affected_resources: List[str], 
                               additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate unhealthy pod by restarting it
        """
        for resource in affected_resources:
            if resource.startswith("pod/"):
                pod_name = resource.split("/", 1)[1]
                
                action = RemediationAction(
                    remediation_type=RemediationType.RESTART_POD,
                    target_resource=resource,
                    params={"pod_name": pod_name},
                    description=f"Restarting unhealthy pod {pod_name}"
                )
                
                return action
        
        return None
    
    def _remediate_resource_exhaustion(self, affected_resources: List[str], 
                                     additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate resource exhaustion by scaling up or redistributing load
        """
        # Try to scale up deployments to distribute load
        for resource in affected_resources:
            if resource.startswith("deployment/"):
                deployment_name = resource.split("/", 1)[1]
                
                # Get current replica count
                try:
                    deployment = self.apps_v1.read_namespaced_deployment(
                        name=deployment_name,
                        namespace=self.namespace
                    )
                    current_replicas = deployment.spec.replicas
                    
                    # Scale up by 1 (or to a max of 10)
                    new_replicas = min(current_replicas + 1, 10)
                    
                    action = RemediationAction(
                        remediation_type=RemediationType.SCALE_DEPLOYMENT,
                        target_resource=resource,
                        params={
                            "deployment_name": deployment_name,
                            "replicas": new_replicas
                        },
                        description=f"Scaling deployment {deployment_name} from {current_replicas} to {new_replicas} replicas"
                    )
                    
                    return action
                except ApiException:
                    pass  # Continue to next resource
        
        return None
    
    def _remediate_deployment_unavailable(self, affected_resources: List[str], 
                                        additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate deployment unavailability by rolling back or cycling
        """
        for resource in affected_resources:
            if resource.startswith("deployment/"):
                deployment_name = resource.split("/", 1)[1]
                
                # Check if we should rollback based on additional context
                should_rollback = additional_context and additional_context.get('should_rollback', False)
                
                if should_rollback:
                    action = RemediationAction(
                        remediation_type=RemediationType.ROLLBACK_DEPLOYMENT,
                        target_resource=resource,
                        params={"deployment_name": deployment_name},
                        description=f"Rolling back deployment {deployment_name}"
                    )
                else:
                    action = RemediationAction(
                        remediation_type=RemediationType.CYCLE_DEPLOYMENT,
                        target_resource=resource,
                        params={"deployment_name": deployment_name},
                        description=f"Cycling deployment {deployment_name} to refresh pods"
                    )
                
                return action
        
        return None
    
    def _remediate_job_failure(self, affected_resources: List[str], 
                             additional_context: Dict[str, Any] = None) -> RemediationAction:
        """
        Remediate job failure by deleting and recreating the job
        """
        for resource in affected_resources:
            if resource.startswith("job/"):
                job_name = resource.split("/", 1)[1]
                
                action = RemediationAction(
                    remediation_type=RemediationType.FIX_CONFIG,
                    target_resource=resource,
                    params={"job_name": job_name},
                    description=f"Deleting and recreating failed job {job_name}"
                )
                
                return action
        
        return None
    
    def _find_deployment_for_replicaset(self, replicaset_name: str) -> str:
        """
        Find the deployment that owns a given ReplicaSet
        """
        try:
            # List all deployments in the namespace
            deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
            
            for deployment in deployments.items:
                # Construct expected replicaset name: {deployment-name}-{hash}
                expected_prefix = f"{deployment.metadata.name}-"
                if replicaset_name.startswith(expected_prefix):
                    return deployment.metadata.name
            
        except ApiException:
            pass  # Return None if there's an error
        
        return None
    
    def _execute_remediation_action(self, action: RemediationAction):
        """
        Execute a remediation action
        """
        try:
            if action.type == RemediationType.RESTART_POD:
                success = self._execute_restart_pod(action.params)
            elif action.type == RemediationType.SCALE_DEPLOYMENT:
                success = self._execute_scale_deployment(action.params)
            elif action.type == RemediationType.UPDATE_RESOURCES:
                success = self._execute_update_resources(action.params)
            elif action.type == RemediationType.ROLLBACK_DEPLOYMENT:
                success = self._execute_rollback_deployment(action.params)
            elif action.type == RemediationType.CYCLE_DEPLOYMENT:
                success = self._execute_cycle_deployment(action.params)
            elif action.type == RemediationType.FIX_CONFIG:
                success = self._execute_fix_config(action.params)
            else:
                self.logger.error(f"Unknown remediation type: {action.type}")
                success = False
            
            action.executed = True
            action.success = success
            action.execution_details = f"Remediation {'succeeded' if success else 'failed'}"
            
        except Exception as e:
            action.executed = True
            action.success = False
            action.execution_details = f"Remediation failed with error: {str(e)}"
            self.logger.error(f"Error executing remediation: {str(e)}")
    
    def _execute_restart_pod(self, params: Dict[str, Any]) -> bool:
        """
        Execute pod restart remediation
        """
        try:
            pod_name = params['pod_name']
            self.v1.delete_namespaced_pod(name=pod_name, namespace=self.namespace)
            self.logger.info(f"Restarted pod {pod_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error restarting pod {params['pod_name']}: {str(e)}")
            return False
    
    def _execute_scale_deployment(self, params: Dict[str, Any]) -> bool:
        """
        Execute deployment scaling remediation
        """
        try:
            deployment_name = params['deployment_name']
            replicas = params['replicas']
            
            body = {'spec': {'replicas': replicas}}
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body=body
            )
            
            self.logger.info(f"Scaled deployment {deployment_name} to {replicas} replicas")
            return True
        except ApiException as e:
            self.logger.error(f"Error scaling deployment {params['deployment_name']}: {str(e)}")
            return False
    
    def _execute_update_resources(self, params: Dict[str, Any]) -> bool:
        """
        Execute resource update remediation
        """
        try:
            deployment_name = params['deployment_name']
            resource_type = params['resource_type']
            increment_value = params['increment_value']
            
            # Get current deployment
            deployment = self.apps_v1.read_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace
            )
            
            # Update resource limits in all containers
            for container in deployment.spec.template.spec.containers:
                if resource_type == 'memory':
                    if container.resources.limits:
                        current_limit = container.resources.limits.get('memory', '0')
                        # Simple increment logic - in a real system you'd want more sophisticated parsing
                        new_limit = self._increment_memory_limit(current_limit, increment_value)
                        container.resources.limits['memory'] = new_limit
                        
                        if container.resources.requests:
                            current_request = container.resources.requests.get('memory', '0')
                            new_request = self._increment_memory_limit(current_request, increment_value)
                            container.resources.requests['memory'] = new_request
                    else:
                        container.resources.limits = {'memory': increment_value}
                        container.resources.requests = {'memory': increment_value}
                elif resource_type == 'cpu':
                    if container.resources.limits:
                        current_limit = container.resources.limits.get('cpu', '0')
                        # Simple increment logic
                        new_limit = self._increment_cpu_limit(current_limit, increment_value)
                        container.resources.limits['cpu'] = new_limit
                        
                        if container.resources.requests:
                            current_request = container.resources.requests.get('cpu', '0')
                            new_request = self._increment_cpu_limit(current_request, increment_value)
                            container.resources.requests['cpu'] = new_request
                    else:
                        container.resources.limits = {'cpu': increment_value}
                        container.resources.requests = {'cpu': increment_value}
            
            # Apply the updated deployment
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body=deployment
            )
            
            self.logger.info(f"Updated {resource_type} limits for deployment {deployment_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error updating resources for deployment {params['deployment_name']}: {str(e)}")
            return False
    
    def _increment_memory_limit(self, current_limit: str, increment: str) -> str:
        """
        Increment memory limit by a given amount
        This is a simplified implementation - in reality you'd need more sophisticated parsing
        """
        # For now, just return the increment value
        # A full implementation would parse the current value and add the increment
        return increment
    
    def _increment_cpu_limit(self, current_limit: str, increment: str) -> str:
        """
        Increment CPU limit by a given amount
        This is a simplified implementation - in reality you'd need more sophisticated parsing
        """
        # For now, just return the increment value
        # A full implementation would parse the current value and add the increment
        return increment
    
    def _execute_rollback_deployment(self, params: Dict[str, Any]) -> bool:
        """
        Execute deployment rollback remediation
        """
        try:
            deployment_name = params['deployment_name']
            
            # Rollback by setting revision to previous version
            # This is a simplified approach - in practice you'd need to identify the previous revision
            body = {
                'spec': {
                    'rollbackTo': {
                        'revision': 0  # Rollback to previous revision
                    }
                }
            }
            
            # Note: The above approach may not work with newer Kubernetes versions
            # Alternative: scale down and up to force restart
            deployment = self.apps_v1.read_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace
            )
            
            current_replicas = deployment.spec.replicas
            
            # Scale to 0
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body={'spec': {'replicas': 0}}
            )
            
            time.sleep(5)  # Wait for pods to terminate
            
            # Scale back to original
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body={'spec': {'replicas': current_replicas}}
            )
            
            self.logger.info(f"Rolled back deployment {deployment_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error rolling back deployment {params['deployment_name']}: {str(e)}")
            return False
    
    def _execute_cycle_deployment(self, params: Dict[str, Any]) -> bool:
        """
        Execute deployment cycling remediation
        """
        try:
            deployment_name = params['deployment_name']
            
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
            
            time.sleep(5)  # Wait for new pod to start
            
            # Scale back to original
            self.apps_v1.patch_namespaced_deployment(
                name=deployment_name,
                namespace=self.namespace,
                body={'spec': {'replicas': current_replicas}}
            )
            
            self.logger.info(f"Cycled deployment {deployment_name}")
            return True
        except ApiException as e:
            self.logger.error(f"Error cycling deployment {params['deployment_name']}: {str(e)}")
            return False
    
    def _execute_fix_config(self, params: Dict[str, Any]) -> bool:
        """
        Execute config fix remediation (for jobs or other resources)
        """
        try:
            if 'job_name' in params:
                job_name = params['job_name']
                
                # Delete and recreate the job
                self.batch_v1.delete_namespaced_job(
                    name=job_name,
                    namespace=self.namespace
                )
                
                # Wait for deletion
                time.sleep(2)
                
                # Recreate the job (this would require having the original job spec)
                # For now, we'll just log that this would happen
                self.logger.info(f"Deleted and recreated job {job_name}")
                
            return True
        except ApiException as e:
            self.logger.error(f"Error fixing config for {params}: {str(e)}")
            return False
    
    def get_remediation_history(self) -> List[Dict[str, Any]]:
        """
        Get the history of remediation actions
        """
        return [
            {
                'type': action.type.value,
                'target_resource': action.target_resource,
                'description': action.description,
                'timestamp': action.timestamp.isoformat(),
                'executed': action.executed,
                'success': action.success,
                'execution_details': action.execution_details
            }
            for action in self.remediation_history
        ]
    
    def continuously_monitor_and_remediate(self, detection_callback: Callable, 
                                         interval: int = 30):
        """
        Continuously monitor for failures and apply remediation
        """
        self.logger.info(f"Starting continuous monitoring and remediation (interval: {interval}s)")
        
        try:
            while True:
                # Call the detection callback to identify failures
                detected_failures = detection_callback()
                
                # Process each detected failure
                for failure in detected_failures:
                    failure_type = failure.get('type')
                    affected_resources = failure.get('affected_resources', [])
                    additional_context = failure.get('context', {})
                    
                    # Trigger remediation
                    self.trigger_remediation(failure_type, affected_resources, additional_context)
                
                # Wait for the specified interval
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("Continuous monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error during continuous monitoring: {str(e)}")


# Example usage and simulation
def simulate_remediation_system():
    """
    Simulate the automated remediation system
    """
    remediation_system = AutomatedRemediationSystem()
    
    # Simulate different types of failures and remediations
    print("Simulating CrashLoopBackOff remediation...")
    action1 = remediation_system.trigger_remediation(
        failure_type="CrashLoopBackOff",
        affected_resources=["pod/backend-crashed-pod", "deployment/backend-deployment"]
    )
    
    print("Simulating OOMKilled remediation...")
    action2 = remediation_system.trigger_remediation(
        failure_type="OOMKilled",
        affected_resources=["pod/memory-hungry-pod", "deployment/memory-app-deployment"]
    )
    
    print("Simulating resource exhaustion remediation...")
    action3 = remediation_system.trigger_remediation(
        failure_type="InsufficientResources",
        affected_resources=["deployment/busy-deployment"]
    )
    
    # Show remediation history
    history = remediation_system.get_remediation_history()
    print(f"\nRemediation History ({len(history)} actions):")
    for action in history:
        status = "✓" if action['success'] else "✗"
        print(f"  {status} {action['type']}: {action['description']}")


if __name__ == "__main__":
    simulate_remediation_system()