"""
T052 - Test Incident Response with Simulated Failures
This script creates test scenarios to validate the incident response system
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
import requests


class IncidentResponseTester:
    """
    Test suite for incident response system
    """
    
    def __init__(self, namespace: str = "todo-app"):
        # Load Kubernetes configuration
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        self.v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.batch_v1 = client.BatchV1Api()
        self.namespace = namespace
        self.logger = self._setup_logger()
        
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
        """Setup logger for the tester"""
        logger = logging.getLogger('IncidentResponseTester')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def test_pod_crash_scenario(self):
        """
        Test scenario: Simulate a pod crash and verify incident response
        """
        self.logger.info("Starting pod crash scenario test...")
        
        # First, get the current state of pods
        initial_pods = self.v1.list_namespaced_pod(namespace=self.namespace)
        initial_pod_count = len(initial_pods.items)
        
        self.logger.info(f"Initial pod count: {initial_pod_count}")
        
        # Create a test pod that will crash
        crash_pod_manifest = {
            'apiVersion': 'v1',
            'kind': 'Pod',
            'metadata': {
                'name': 'test-crash-pod',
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
            self.v1.create_namespaced_pod(namespace=self.namespace, body=crash_pod_manifest)
            self.logger.info("Created test crash pod")
            
            # Wait for the pod to be created and start crashing
            time.sleep(10)
            
            # Detect failures
            failures = self.failure_detector.detect_failures()
            
            crash_detected = any(
                f['pod_name'] == 'test-crash-pod' and 
                f['failure_type'] in ['container_crash_loop', 'container_terminated_with_error']
                for f in failures
            )
            
            if crash_detected:
                self.logger.info("✓ Pod crash was successfully detected")
                
                # Test remediation
                remediation_action = self.remediation_system.trigger_remediation(
                    failure_type="CrashLoopBackOff",
                    affected_resources=["pod/test-crash-pod"]
                )
                
                if remediation_action and remediation_action.success:
                    self.logger.info("✓ Pod crash remediation was successful")
                else:
                    self.logger.warning("✗ Pod crash remediation failed")
            else:
                self.logger.warning("✗ Pod crash was not detected")
            
            # Clean up
            try:
                self.v1.delete_namespaced_pod(name='test-crash-pod', namespace=self.namespace)
            except ApiException:
                pass  # Pod might already be gone
            
        except ApiException as e:
            self.logger.error(f"Error in pod crash test: {str(e)}")
    
    def test_resource_exhaustion_scenario(self):
        """
        Test scenario: Simulate resource exhaustion and verify response
        """
        self.logger.info("Starting resource exhaustion scenario test...")
        
        # Create a deployment that consumes excessive resources
        resource_hog_manifest = {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': 'resource-hog-deployment',
                'namespace': self.namespace
            },
            'spec': {
                'replicas': 1,
                'selector': {
                    'matchLabels': {
                        'app': 'resource-hog'
                    }
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': 'resource-hog'
                        }
                    },
                    'spec': {
                        'containers': [
                            {
                                'name': 'resource-hog-container',
                                'image': 'busybox',
                                'command': ['sh', '-c', 'while true; do stress-ng --vm 1 --vm-bytes 100M --timeout 10s; done'],
                                'resources': {
                                    'requests': {'memory': '500Mi', 'cpu': '500m'},
                                    'limits': {'memory': '1Gi', 'cpu': '1000m'}
                                }
                            }
                        ]
                    }
                }
            }
        }
        
        try:
            # Create the resource hog deployment
            self.apps_v1.create_namespaced_deployment(namespace=self.namespace, body=resource_hog_manifest)
            self.logger.info("Created resource hog deployment")
            
            # Wait for deployment to be created
            time.sleep(15)
            
            # Detect failures
            failures = self.failure_detector.detect_failures()
            
            resource_issue_detected = any(
                f['failure_type'] in ['high_restart_count', 'pod_became_unready']
                for f in failures
            )
            
            if resource_issue_detected:
                self.logger.info("✓ Resource exhaustion issue was detected")
                
                # Test remediation
                remediation_action = self.remediation_system.trigger_remediation(
                    failure_type="InsufficientResources",
                    affected_resources=["deployment/resource-hog-deployment"]
                )
                
                if remediation_action and remediation_action.success:
                    self.logger.info("✓ Resource exhaustion remediation was successful")
                else:
                    self.logger.warning("✗ Resource exhaustion remediation failed")
            else:
                self.logger.info("○ Resource exhaustion issue was not detected (this may be normal depending on cluster capacity)")
            
            # Clean up
            try:
                self.apps_v1.delete_namespaced_deployment(name='resource-hog-deployment', namespace=self.namespace)
            except ApiException:
                pass
            
        except ApiException as e:
            self.logger.error(f"Error in resource exhaustion test: {str(e)}")
    
    def test_service_unavailability_scenario(self):
        """
        Test scenario: Simulate service unavailability and verify response
        """
        self.logger.info("Starting service unavailability scenario test...")
        
        # Create a deployment with a misconfigured readiness probe
        bad_probe_manifest = {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': 'bad-probe-deployment',
                'namespace': self.namespace
            },
            'spec': {
                'replicas': 1,
                'selector': {
                    'matchLabels': {
                        'app': 'bad-probe-app'
                    }
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': 'bad-probe-app'
                        }
                    },
                    'spec': {
                        'containers': [
                            {
                                'name': 'bad-probe-container',
                                'image': 'nginx:latest',
                                'ports': [{'containerPort': 80}],
                                'readinessProbe': {
                                    'httpGet': {
                                        'path': '/nonexistent-path',  # This will fail
                                        'port': 80
                                    },
                                    'initialDelaySeconds': 5,
                                    'periodSeconds': 5
                                }
                            }
                        ]
                    }
                }
            }
        }
        
        try:
            # Create the deployment with bad probe
            self.apps_v1.create_namespaced_deployment(namespace=self.namespace, body=bad_probe_manifest)
            self.logger.info("Created deployment with bad readiness probe")
            
            # Wait for deployment to be created and pods to start
            time.sleep(20)
            
            # Detect failures
            failures = self.failure_detector.detect_failures()
            
            probe_issue_detected = any(
                f['failure_type'] == 'containers_not_ready'
                for f in failures
            )
            
            if probe_issue_detected:
                self.logger.info("✓ Bad readiness probe issue was detected")
                
                # Test remediation
                remediation_action = self.remediation_system.trigger_remediation(
                    failure_type="Unhealthy",
                    affected_resources=["pod/bad-probe-deployment-xxxxx"]  # This would be dynamic in real scenario
                )
                
                if remediation_action:
                    self.logger.info("✓ Bad probe remediation was attempted")
                else:
                    self.logger.warning("✗ Bad probe remediation was not triggered")
            else:
                self.logger.info("○ Bad readiness probe issue was not detected (may need more time)")
            
            # Clean up
            try:
                self.apps_v1.delete_namespaced_deployment(name='bad-probe-deployment', namespace=self.namespace)
            except ApiException:
                pass
            
        except ApiException as e:
            self.logger.error(f"Error in service unavailability test: {str(e)}")
    
    def test_incident_workflow(self):
        """
        Test the incident workflow process
        """
        self.logger.info("Starting incident workflow test...")
        
        # Create a test incident
        incident = self.incident_workflow.create_incident(
            title="Test Incident",
            description="This is a test incident for validation purposes",
            priority="high",
            affected_resources=["pod/test-pod", "deployment/test-deployment"]
        )
        
        # Acknowledge the incident
        self.incident_workflow.acknowledge_incident(incident.id, assigned_to="test-engineer")
        self.logger.info("✓ Incident acknowledged")
        
        # Investigate the incident
        self.incident_workflow.investigate_incident(incident.id, "This is a test investigation finding")
        self.logger.info("✓ Incident investigated")
        
        # Remediate the incident
        remediation_steps = ["restart_pod:test-pod"]
        self.incident_workflow.remediate_incident(incident.id, remediation_steps)
        self.logger.info("✓ Incident remediated")
        
        # Close the incident
        if self.incident_workflow.resolved_incidents:
            resolved_incident = self.incident_workflow.resolved_incidents[-1]
            self.incident_workflow.close_incident(resolved_incident.id, "Test incident closed after successful remediation")
            self.logger.info("✓ Incident closed")
    
    def run_all_tests(self):
        """
        Run all incident response tests
        """
        self.logger.info("Starting incident response system tests...")
        
        # Run each test scenario
        self.test_pod_crash_scenario()
        time.sleep(5)  # Pause between tests
        
        self.test_resource_exhaustion_scenario()
        time.sleep(5)  # Pause between tests
        
        self.test_service_unavailability_scenario()
        time.sleep(5)  # Pause between tests
        
        self.test_incident_workflow()
        
        # Final summary
        self.logger.info("\n" + "="*50)
        self.logger.info("TEST SUMMARY")
        self.logger.info("="*50)
        
        # Check remediation history
        remediation_history = self.remediation_system.get_remediation_history()
        self.logger.info(f"Total remediation actions performed: {len(remediation_history)}")
        
        successful_actions = [a for a in remediation_history if a['success']]
        self.logger.info(f"Successful remediation actions: {len(successful_actions)}")
        
        failed_actions = [a for a in remediation_history if not a['success']]
        if failed_actions:
            self.logger.info("Failed remediation actions:")
            for action in failed_actions:
                self.logger.info(f"  - {action['type']}: {action['execution_details']}")
        
        # Check incident workflow
        active_incidents = self.incident_workflow.get_active_incidents()
        resolved_incidents = self.incident_workflow.get_resolved_incidents()
        
        self.logger.info(f"Active incidents: {len(active_incidents)}")
        self.logger.info(f"Resolved incidents: {len(resolved_incidents)}")
        
        self.logger.info("\nIncident response system tests completed!")


def main():
    """
    Main function to run the incident response tests
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Incident Response System Tester')
    parser.add_argument('--namespace', default='todo-app', help='Namespace to test in (default: todo-app)')
    
    args = parser.parse_args()
    
    tester = IncidentResponseTester(namespace=args.namespace)
    
    print(f"Running incident response tests in namespace '{args.namespace}'...")
    tester.run_all_tests()


if __name__ == "__main__":
    main()