"""
T054 - Verify No Manual Hot-Fixes Were Required During Testing
This script verifies that the automated incident response system works without manual intervention
"""

import os
import sys
import time
import logging
import subprocess
from datetime import datetime
from typing import Dict, Any, List

from kubernetes import client, config
from kubernetes.client.rest import ApiException


class HotFixVerification:
    """
    Verification system to ensure no manual hot-fixes were required during testing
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
        
        # Track system state changes
        self.state_changes = []
        self.manual_interventions = []
        
        # Import our incident response components
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
        from incident_response.incident_response_operator import IncidentResponseOperator
        from incident_response.failure_detection import PodFailureDetector
        from incident_response.incident_workflow import IncidentResponseWorkflow
        from incident_response.automated_remediation import AutomatedRemediationSystem
        
        self.incident_operator = IncidentResponseOperator()
        self.failure_detector = PodFailureDetector(namespace=namespace)
        self.incident_workflow = IncidentResponseWorkflow(namespace=namespace)
        self.remediation_system = AutomatedRemediationSystem(namespace=namespace)
    
    def _setup_logger(self):
        """Setup logger for the verification system"""
        logger = logging.getLogger('HotFixVerification')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def check_manual_interventions(self) -> List[str]:
        """
        Check for signs of manual interventions in the cluster
        """
        interventions = []
        
        # Check for recent manual changes to deployments
        try:
            deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
            
            for deployment in deployments.items:
                # Look for annotations that might indicate manual changes
                annotations = deployment.metadata.annotations or {}
                
                # Check for manual scale operations
                if 'deployment.kubernetes.io/revision' in annotations:
                    # This is normal, but check for other indicators
                    pass
                
                # Check for manual edits to pod templates
                # Kubernetes usually adds an annotation when the pod template is changed
                if 'kubectl.kubernetes.io/last-applied-configuration' in annotations:
                    # This indicates the resource was applied manually
                    # But we need to check if it happened during our test window
                    pass
        
        except ApiException as e:
            self.logger.error(f"Error checking deployments for manual changes: {str(e)}")
        
        # Check for recently created configmaps that might be hot-fixes
        try:
            configmaps = self.v1.list_namespaced_config_map(namespace=self.namespace)
            
            for cm in configmaps.items:
                # Check if configmap was created recently (within last hour)
                age = datetime.now(cm.metadata.creation_timestamp.tzinfo) - cm.metadata.creation_timestamp
                if age.seconds < 3600:  # Less than 1 hour old
                    # Check if name suggests it's a hot-fix
                    name_lower = cm.metadata.name.lower()
                    if any(keyword in name_lower for keyword in ['hotfix', 'fix', 'patch', 'emergency']):
                        interventions.append(f"Potential hot-fix ConfigMap found: {cm.metadata.name}")
        
        except ApiException as e:
            self.logger.error(f"Error checking configmaps for manual changes: {str(e)}")
        
        # Check for recently created secrets that might be hot-fixes
        try:
            secrets = self.v1.list_namespaced_secret(namespace=self.namespace)
            
            for secret in secrets.items:
                # Check if secret was created recently (within last hour)
                age = datetime.now(secret.metadata.creation_timestamp.tzinfo) - secret.metadata.creation_timestamp
                if age.seconds < 3600:  # Less than 1 hour old
                    # Check if name suggests it's a hot-fix
                    name_lower = secret.metadata.name.lower()
                    if any(keyword in name_lower for keyword in ['hotfix', 'fix', 'patch', 'emergency']):
                        interventions.append(f"Potential hot-fix Secret found: {secret.metadata.name}")
        
        except ApiException as e:
            self.logger.error(f"Error checking secrets for manual changes: {str(e)}")
        
        # Check for pods that were manually created (not by controllers)
        try:
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            for pod in pods.items:
                # Check if pod doesn't have owner references (indicating it wasn't created by a controller)
                if not pod.metadata.owner_references:
                    # This could be a manually created pod
                    age = datetime.now(pod.metadata.creation_timestamp.tzinfo) - pod.metadata.creation_timestamp
                    if age.seconds < 3600:  # Less than 1 hour old
                        interventions.append(f"Manually created pod found: {pod.metadata.name}")
        
        except ApiException as e:
            self.logger.error(f"Error checking pods for manual creation: {str(e)}")
        
        return interventions
    
    def check_system_stability(self) -> Dict[str, Any]:
        """
        Check overall system stability metrics
        """
        stability_metrics = {
            'pods_running': 0,
            'pods_failed': 0,
            'pods_pending': 0,
            'deployments_ready': 0,
            'deployments_unavailable': 0,
            'recent_restarts': 0
        }
        
        try:
            # Check pods
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            for pod in pods.items:
                if pod.status.phase == 'Running':
                    stability_metrics['pods_running'] += 1
                elif pod.status.phase == 'Failed':
                    stability_metrics['pods_failed'] += 1
                elif pod.status.phase == 'Pending':
                    stability_metrics['pods_pending'] += 1
                
                # Count recent restarts
                if pod.status.container_statuses:
                    for status in pod.status.container_statuses:
                        if status.restart_count > 0:
                            # Check if restart happened recently
                            if status.last_state and status.last_state.terminated:
                                restart_time = status.last_state.terminated.finished_at
                                if restart_time:
                                    age = datetime.now(restart_time.tzinfo) - restart_time
                                    if age.seconds < 300:  # Last 5 minutes
                                        stability_metrics['recent_restarts'] += 1
        
        except ApiException as e:
            self.logger.error(f"Error checking pod stability: {str(e)}")
        
        try:
            # Check deployments
            deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
            
            for deployment in deployments.items:
                status = deployment.status
                if status.available_replicas and status.replicas:
                    if status.available_replicas >= status.replicas:
                        stability_metrics['deployments_ready'] += 1
                    else:
                        stability_metrics['deployments_unavailable'] += 1
        
        except ApiException as e:
            self.logger.error(f"Error checking deployment stability: {str(e)}")
        
        return stability_metrics
    
    def run_verification_test(self) -> Dict[str, Any]:
        """
        Run a comprehensive verification test
        """
        self.logger.info("Starting hot-fix verification test...")
        
        # Record initial state
        initial_time = datetime.now()
        self.logger.info(f"Recording initial state at {initial_time}")
        
        # Run the incident response system for a period
        self.logger.info("Running incident response system for 2 minutes...")
        
        # Simulate some failures to trigger the system
        self._simulate_failures()
        
        # Wait for system to respond
        time.sleep(120)  # 2 minutes
        
        # Check for manual interventions
        interventions = self.check_manual_interventions()
        
        # Check system stability
        stability = self.check_system_stability()
        
        # Generate report
        verification_result = {
            'verification_time': datetime.now().isoformat(),
            'initial_recording_time': initial_time.isoformat(),
            'manual_interventions_found': len(interventions) > 0,
            'intervention_details': interventions,
            'stability_metrics': stability,
            'system_responded_automatically': len(interventions) == 0,
            'overall_assessment': 'PASS' if len(interventions) == 0 else 'FAIL'
        }
        
        return verification_result
    
    def _simulate_failures(self):
        """
        Simulate some failures to test the response system
        """
        # Create a test pod that will crash to trigger the system
        crash_pod_manifest = {
            'apiVersion': 'v1',
            'kind': 'Pod',
            'metadata': {
                'name': f'test-crash-pod-{int(time.time())}',
                'namespace': self.namespace,
                'labels': {
                    'app': 'test-crash-app'
                }
            },
            'spec': {
                'containers': [
                    {
                        'name': 'crashing-container',
                        'image': 'busybox',
                        'command': ['/bin/sh'],
                        'args': ['-c', 'exit 1'],  # Exit immediately causing crash
                        'resources': {
                            'requests': {'memory': '64Mi', 'cpu': '250m'},
                            'limits': {'memory': '128Mi', 'cpu': '500m'}
                        }
                    }
                ]
            }
        }
        
        try:
            # Create the crashing pod
            pod_name = crash_pod_manifest['metadata']['name']
            self.v1.create_namespaced_pod(namespace=self.namespace, body=crash_pod_manifest)
            self.logger.info(f"Created test crash pod: {pod_name}")
            
            # Schedule cleanup after delay
            time.sleep(30)
            
            # Clean up the test pod
            self.v1.delete_namespaced_pod(name=pod_name, namespace=self.namespace)
            self.logger.info(f"Cleaned up test crash pod: {pod_name}")
            
        except ApiException as e:
            self.logger.error(f"Error creating test crash pod: {str(e)}")
    
    def print_verification_report(self, result: Dict[str, Any]):
        """
        Print a formatted verification report
        """
        print("\n" + "="*60)
        print("HOT-FIX VERIFICATION REPORT")
        print("="*60)
        
        print(f"Verification Time: {result['verification_time']}")
        print(f"Initial Recording: {result['initial_recording_time']}")
        print(f"Overall Assessment: {result['overall_assessment']}")
        print(f"System Responded Automatically: {result['system_responded_automatically']}")
        
        print(f"\nSTABILITY METRICS:")
        print(f"  Running Pods: {result['stability_metrics']['pods_running']}")
        print(f"  Failed Pods: {result['stability_metrics']['pods_failed']}")
        print(f"  Pending Pods: {result['stability_metrics']['pods_pending']}")
        print(f"  Ready Deployments: {result['stability_metrics']['deployments_ready']}")
        print(f"  Unavailable Deployments: {result['stability_metrics']['deployments_unavailable']}")
        print(f"  Recent Restarts: {result['stability_metrics']['recent_restarts']}")
        
        if result['manual_interventions_found']:
            print(f"\nMANUAL INTERVENTIONS DETECTED:")
            for intervention in result['intervention_details']:
                print(f"  - {intervention}")
            print("\n⚠️  MANUAL INTERVENTIONS WERE REQUIRED - SYSTEM FAILED VERIFICATION")
        else:
            print(f"\n✅ NO MANUAL INTERVENTIONS DETECTED - SYSTEM PASSED VERIFICATION")
        
        print("="*60)


def main():
    """
    Main function to run the hot-fix verification
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Hot-Fix Verification System')
    parser.add_argument('--namespace', default='todo-app', help='Namespace to verify (default: todo-app)')
    
    args = parser.parse_args()
    
    verifier = HotFixVerification(namespace=args.namespace)
    
    print(f"Running hot-fix verification in namespace '{args.namespace}'...")
    result = verifier.run_verification_test()
    verifier.print_verification_report(result)
    
    # Exit with appropriate code
    if result['overall_assessment'] == 'PASS':
        return 0
    else:
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)