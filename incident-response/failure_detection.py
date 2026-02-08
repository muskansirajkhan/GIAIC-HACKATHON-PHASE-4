"""
T049 - Automated Failure Detection for Pods
This script implements automated failure detection for pods in the Kubernetes cluster
"""

import os
import sys
import time
import logging
from datetime import datetime
from typing import List, Dict, Any

from kubernetes import client, config
from kubernetes.client.rest import ApiException
import json


class PodFailureDetector:
    """
    Automated failure detection system for Kubernetes pods
    """
    
    def __init__(self, namespace: str = "todo-app"):
        # Load Kubernetes configuration
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        self.v1 = client.CoreV1Api()
        self.namespace = namespace
        self.logger = self._setup_logger()
        
        # Track pod states to detect changes
        self.pod_states = {}
        
    def _setup_logger(self):
        """Setup logger for the failure detector"""
        logger = logging.getLogger('PodFailureDetector')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def detect_failures(self) -> List[Dict[str, Any]]:
        """
        Detect pod failures by comparing current state with previous state
        """
        current_failures = []
        
        try:
            # Get all pods in the namespace
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            for pod in pods.items:
                pod_name = pod.metadata.name
                pod_phase = pod.status.phase
                pod_conditions = pod.status.conditions or []
                
                # Store current state for comparison next time
                current_state = {
                    'phase': pod_phase,
                    'conditions': [(c.type, c.status, getattr(c, 'reason', None)) for c in pod_conditions],
                    'container_statuses': self._extract_container_statuses(pod.status.container_statuses or [])
                }
                
                # Check for failures
                failure_info = self._check_pod_for_failures(pod, current_state)
                
                if failure_info:
                    current_failures.append({
                        'pod_name': pod_name,
                        'failure_type': failure_info['type'],
                        'severity': failure_info['severity'],
                        'message': failure_info['message'],
                        'timestamp': datetime.now().isoformat()
                    })
                
                # Update stored state
                self.pod_states[pod_name] = current_state
                
        except ApiException as e:
            self.logger.error(f"Error detecting pod failures: {str(e)}")
        
        return current_failures
    
    def _extract_container_statuses(self, container_statuses):
        """Extract relevant information from container statuses"""
        extracted = []
        for status in container_statuses:
            extracted.append({
                'name': status.name,
                'ready': status.ready,
                'restart_count': status.restart_count,
                'state': self._extract_container_state(status.state),
                'last_state': self._extract_container_state(status.last_state)
            })
        return extracted
    
    def _extract_container_state(self, state):
        """Extract state information from container state object"""
        if not state:
            return None
        
        if state.running:
            return {'running': True, 'started_at': str(state.running.started_at)}
        elif state.waiting:
            return {'waiting': True, 'reason': state.waiting.reason, 'message': state.waiting.message}
        elif state.terminated:
            return {
                'terminated': True, 
                'exit_code': state.terminated.exit_code,
                'reason': state.terminated.reason,
                'message': state.terminated.message
            }
        return None
    
    def _check_pod_for_failures(self, pod, current_state) -> Dict[str, str]:
        """
        Check a single pod for various types of failures
        """
        pod_name = pod.metadata.name
        previous_state = self.pod_states.get(pod_name)
        
        # Check pod phase
        if current_state['phase'] == 'Failed':
            return {
                'type': 'pod_failed',
                'severity': 'critical',
                'message': f"Pod {pod_name} has failed with reason: {getattr(pod.status, 'reason', 'Unknown')}"
            }
        
        if current_state['phase'] == 'Pending':
            # Check if pod has been pending for too long (more than 5 minutes)
            creation_time = pod.metadata.creation_timestamp
            if creation_time and (datetime.now(creation_time.tzinfo) - creation_time).seconds > 300:
                return {
                    'type': 'pod_pending_timeout',
                    'severity': 'high',
                    'message': f"Pod {pod_name} has been in Pending state for more than 5 minutes"
                }
        
        # Check pod conditions
        for condition in current_state['conditions']:
            cond_type, cond_status, cond_reason = condition
            if cond_type == 'Ready' and cond_status == 'False':
                if cond_reason == 'ContainersNotReady':
                    return {
                        'type': 'containers_not_ready',
                        'severity': 'high',
                        'message': f"Containers in pod {pod_name} are not ready"
                    }
            elif cond_type == 'PodScheduled' and cond_status == 'False':
                return {
                    'type': 'pod_scheduling_failed',
                    'severity': 'high',
                    'message': f"Pod {pod_name} failed to schedule: {cond_reason}"
                }
        
        # Check container statuses
        for container_status in current_state['container_statuses']:
            # Check for crash loop backoff
            if (container_status['state'] and 
                'waiting' in container_status['state'] and 
                container_status['state']['reason'] == 'CrashLoopBackOff'):
                return {
                    'type': 'container_crash_loop',
                    'severity': 'high',
                    'message': f"Container {container_status['name']} in pod {pod_name} is in CrashLoopBackOff"
                }
            
            # Check for high restart count
            if container_status['restart_count'] > 5:
                return {
                    'type': 'high_restart_count',
                    'severity': 'medium',
                    'message': f"Container {container_status['name']} in pod {pod_name} has restarted {container_status['restart_count']} times"
                }
            
            # Check for terminated containers
            if (container_status['last_state'] and 
                'terminated' in container_status['last_state']):
                term_info = container_status['last_state']['terminated']
                if term_info['exit_code'] != 0:
                    return {
                        'type': 'container_terminated_with_error',
                        'severity': 'medium',
                        'message': f"Container {container_status['name']} in pod {pod_name} terminated with exit code {term_info['exit_code']}"
                    }
        
        # Check for state changes that indicate problems
        if previous_state:
            # Check if pod transitioned from Running to Failed
            if (previous_state['phase'] == 'Running' and 
                current_state['phase'] == 'Failed'):
                return {
                    'type': 'pod_transitioned_to_failed',
                    'severity': 'critical',
                    'message': f"Pod {pod_name} transitioned from Running to Failed"
                }
            
            # Check if pod went from Ready to Not Ready
            prev_ready = any(c[0] == 'Ready' and c[1] == 'True' for c in previous_state['conditions'])
            curr_ready = any(c[0] == 'Ready' and c[1] == 'True' for c in current_state['conditions'])
            
            if prev_ready and not curr_ready:
                return {
                    'type': 'pod_became_unready',
                    'severity': 'high',
                    'message': f"Pod {pod_name} became unready"
                }
        
        # No failures detected
        return None
    
    def continuously_detect(self, interval: int = 30):
        """
        Continuously run failure detection at specified intervals
        """
        self.logger.info(f"Starting continuous failure detection (interval: {interval}s)")
        
        try:
            while True:
                failures = self.detect_failures()
                
                if failures:
                    self.logger.warning(f"Detected {len(failures)} failures:")
                    for failure in failures:
                        self.logger.warning(f"  - {failure['pod_name']}: {failure['message']} (Severity: {failure['severity']})")
                        
                        # Trigger alert or notification here
                        self._trigger_alert(failure)
                else:
                    self.logger.info("No failures detected in this cycle")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("Failure detection stopped by user")
        except Exception as e:
            self.logger.error(f"Error during failure detection: {str(e)}")
    
    def _trigger_alert(self, failure_info: Dict[str, Any]):
        """
        Trigger an alert/notification for the detected failure
        """
        # In a real implementation, this would send alerts to monitoring systems
        # like PagerDuty, Slack, email, etc.
        alert_message = (
            f"FAILURE ALERT: {failure_info['message']}\n"
            f"Pod: {failure_info['pod_name']}\n"
            f"Severity: {failure_info['severity']}\n"
            f"Time: {failure_info['timestamp']}"
        )
        
        # Log the alert
        self.logger.critical(alert_message)
        
        # In a real system, you would integrate with your alerting system here
        # For example: send to Slack webhook, PagerDuty, etc.


def main():
    """
    Main function to run the pod failure detector
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Kubernetes Pod Failure Detector')
    parser.add_argument('--namespace', default='todo-app', help='Namespace to monitor (default: todo-app)')
    parser.add_argument('--interval', type=int, default=30, help='Detection interval in seconds (default: 30)')
    
    args = parser.parse_args()
    
    detector = PodFailureDetector(namespace=args.namespace)
    
    print(f"Starting pod failure detection in namespace '{args.namespace}'...")
    print(f"Detection interval: {args.interval} seconds")
    
    # Run a single detection cycle for testing
    failures = detector.detect_failures()
    
    if failures:
        print(f"Detected {len(failures)} failures:")
        for failure in failures:
            print(f"  - {failure['pod_name']}: {failure['message']} (Severity: {failure['severity']})")
    else:
        print("No failures detected in this cycle")
    
    # Uncomment the next line to run continuously
    # detector.continuously_detect(args.interval)


if __name__ == "__main__":
    main()