"""
Main entrypoint for the Incident Response System
This module coordinates all incident response components
"""

import os
import sys
import time
import signal
import logging
from datetime import datetime
from typing import Dict, Any

# Add the parent directory to the path so we can import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from incident_response.incident_response_operator import IncidentResponseOperator
from incident_response.failure_detection import PodFailureDetector
from incident_response.incident_workflow import IncidentResponseWorkflow
from incident_response.automated_remediation import AutomatedRemediationSystem


class IncidentResponseSystem:
    """
    Main coordinator for the incident response system
    """
    
    def __init__(self, namespace: str = "todo-app"):
        self.namespace = namespace
        self.logger = self._setup_logger()
        
        # Initialize all components
        self.operator = IncidentResponseOperator()
        self.failure_detector = PodFailureDetector(namespace=namespace)
        self.workflow = IncidentResponseWorkflow(namespace=namespace)
        self.remediation_system = AutomatedRemediationSystem(namespace=namespace)
        
        # Control flags
        self.running = False
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _setup_logger(self):
        """Setup logger for the system"""
        logger = logging.getLogger('IncidentResponseSystem')
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def run(self, detection_interval: int = 30, remediation_interval: int = 60):
        """
        Run the incident response system continuously
        """
        self.logger.info("Starting Incident Response System...")
        self.running = True
        
        # Initialize timing
        last_detection = datetime.now()
        last_remediation_check = datetime.now()
        
        try:
            while self.running:
                current_time = datetime.now()
                
                # Run failure detection if enough time has passed
                if (current_time - last_detection).seconds >= detection_interval:
                    self.logger.info("Running failure detection cycle...")
                    
                    # Detect failures
                    failures = self.failure_detector.detect_failures()
                    
                    if failures:
                        self.logger.warning(f"Detected {len(failures)} failures:")
                        for failure in failures:
                            self.logger.warning(f"  - {failure['pod_name']}: {failure['message']} (Severity: {failure['severity']})")
                            
                            # Create incident for each failure
                            from incident_response.incident_workflow import IncidentPriority
                            priority_map = {
                                'low': IncidentPriority.LOW,
                                'medium': IncidentPriority.MEDIUM,
                                'high': IncidentPriority.HIGH,
                                'critical': IncidentPriority.CRITICAL
                            }
                            
                            priority = priority_map.get(failure['severity'], IncidentPriority.MEDIUM)
                            
                            incident = self.workflow.create_incident(
                                title=f"Automatic Incident: {failure['failure_type']}",
                                description=failure['message'],
                                priority=priority,
                                affected_resources=failure['affected_resources']
                            )
                            
                            # Acknowledge and investigate automatically
                            self.workflow.acknowledge_incident(incident.id, assigned_to="auto-system")
                            self.workflow.investigate_incident(incident.id, "Automatically detected by system")
                            
                            # Trigger remediation
                            remediation_type = self._map_failure_to_remediation(failure['failure_type'])
                            if remediation_type:
                                self.remediation_system.trigger_remediation(
                                    failure_type=remediation_type,
                                    affected_resources=failure['affected_resources']
                                )
                    
                    last_detection = current_time
                
                # Check for remediation opportunities periodically
                if (current_time - last_remediation_check).seconds >= remediation_interval:
                    # Perform any periodic maintenance tasks here
                    last_remediation_check = current_time
                
                # Small sleep to prevent busy waiting
                time.sleep(1)
                
        except Exception as e:
            self.logger.error(f"Error in main loop: {str(e)}")
        finally:
            self.logger.info("Incident Response System stopped.")
    
    def _map_failure_to_remediation(self, failure_type: str) -> str:
        """
        Map failure types to appropriate remediation types
        """
        mapping = {
            'pod_failed': 'PodFailed',
            'pod_pending_timeout': 'PodPendingTimeout',
            'containers_not_ready': 'Unhealthy',
            'pod_scheduling_failed': 'PodSchedulingFailed',
            'container_crash_loop': 'CrashLoopBackOff',
            'high_restart_count': 'HighRestartCount',
            'container_terminated_with_error': 'ContainerTerminatedWithError',
            'pod_transitioned_to_failed': 'PodTransitionedToFailed',
            'pod_became_unready': 'Unhealthy'
        }
        
        return mapping.get(failure_type, failure_type)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current status of the incident response system
        """
        active_incidents = self.workflow.get_active_incidents()
        resolved_incidents = self.workflow.get_resolved_incidents()
        remediation_history = self.remediation_system.get_remediation_history()
        
        return {
            'system_running': self.running,
            'active_incidents': len(active_incidents),
            'resolved_incidents': len(resolved_incidents),
            'remediation_actions': len(remediation_history),
            'last_detection': getattr(self, '_last_detection', 'Never'),
            'components': {
                'operator_initialized': self.operator is not None,
                'failure_detector_initialized': self.failure_detector is not None,
                'workflow_initialized': self.workflow is not None,
                'remediation_system_initialized': self.remediation_system is not None
            }
        }


def main():
    """
    Main entrypoint
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Incident Response System')
    parser.add_argument('--namespace', default='todo-app', help='Namespace to monitor (default: todo-app)')
    parser.add_argument('--detection-interval', type=int, default=30, help='Detection interval in seconds (default: 30)')
    parser.add_argument('--remediation-interval', type=int, default=60, help='Remediation check interval in seconds (default: 60)')
    parser.add_argument('--mode', choices=['continuous', 'once'], default='continuous', 
                       help='Run mode: continuous monitoring or single check (default: continuous)')
    
    args = parser.parse_args()
    
    system = IncidentResponseSystem(namespace=args.namespace)
    
    if args.mode == 'once':
        # Run a single detection and remediation cycle
        print(f"Running single incident response cycle in namespace '{args.namespace}'...")
        
        # Detect failures
        failures = system.failure_detector.detect_failures()
        
        print(f"Detected {len(failures)} failures:")
        for failure in failures:
            print(f"  - {failure['pod_name']}: {failure['message']} (Severity: {failure['severity']})")
        
        # Create incidents and trigger remediation
        for failure in failures:
            from incident_response.incident_workflow import IncidentPriority
            priority_map = {
                'low': IncidentPriority.LOW,
                'medium': IncidentPriority.MEDIUM,
                'high': IncidentPriority.HIGH,
                'critical': IncidentPriority.CRITICAL
            }
            
            priority = priority_map.get(failure['severity'], IncidentPriority.MEDIUM)
            
            incident = system.workflow.create_incident(
                title=f"Automatic Incident: {failure['failure_type']}",
                description=failure['message'],
                priority=priority,
                affected_resources=failure['affected_resources']
            )
            
            system.workflow.acknowledge_incident(incident.id, assigned_to="auto-system")
            system.workflow.investigate_incident(incident.id, "Automatically detected by system")
            
            remediation_type = system._map_failure_to_remediation(failure['failure_type'])
            if remediation_type:
                system.remediation_system.trigger_remediation(
                    failure_type=remediation_type,
                    affected_resources=failure['affected_resources']
                )
        
        # Show status
        status = system.get_status()
        print(f"\nStatus after single cycle:")
        print(f"  Active incidents: {status['active_incidents']}")
        print(f"  Resolved incidents: {status['resolved_incidents']}")
        print(f"  Remediation actions: {status['remediation_actions']}")
        
    else:
        # Run continuously
        print(f"Starting continuous incident response in namespace '{args.namespace}'...")
        print(f"Detection interval: {args.detection_interval}s")
        print(f"Remediation interval: {args.remediation_interval}s")
        
        system.run(
            detection_interval=args.detection_interval,
            remediation_interval=args.remediation_interval
        )


if __name__ == "__main__":
    main()