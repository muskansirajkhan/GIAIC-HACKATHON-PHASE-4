"""
AI DevOps Operator for Natural Language Commands
Handles natural language processing for Kubernetes cluster operations
"""

import os
import re
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import subprocess
import yaml
import requests

class AIDevOpsOperator:
    """
    AI DevOps Operator that translates natural language commands to Kubernetes operations
    """

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        self.kubectl_available = self._check_kubectl()
        self.namespace = self.config.get('cluster_config', {}).get('namespace', 'todo-app')

    def _load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Load configuration from file"""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'config.json')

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
                "scaling_rules": {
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
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing config file: {str(e)}, using defaults")
            return {
                "cluster_config": {
                    "namespace": "todo-app",
                    "context": "",
                    "api_server": ""
                },
                "scaling_rules": {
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
        
    def _setup_logger(self):
        """Setup logger for the operator"""
        logger = logging.getLogger('AIDevOpsOperator')
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def _check_kubectl(self) -> bool:
        """Check if kubectl is available"""
        try:
            result = subprocess.run(['kubectl', 'version', '--client'], 
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except FileNotFoundError:
            self.logger.error("kubectl is not installed or not in PATH")
            return False
        except Exception as e:
            self.logger.error(f"Error checking kubectl: {str(e)}")
            return False
    
    def parse_natural_language_command(self, command: str) -> Dict[str, Any]:
        """
        Parse natural language command and extract operation details
        
        Args:
            command: Natural language command string
            
        Returns:
            Dictionary with parsed operation details
        """
        command = command.lower().strip()
        
        # Define patterns for different operations
        patterns = {
            'scale': [
                r'scale\s+(?P<resource>\w+)\s+(?P<name>\w+)\s+to\s+(?P<replicas>\d+)',
                r'set\s+(?P<resource>\w+)\s+(?P<name>\w+)\s+replicas?\s+to\s+(?P<replicas>\d+)',
                r'increase\s+(?P<resource>\w+)\s+(?P<name>\w+)\s+to\s+(?P<replicas>\d+)\s+replicas?',
                r'decrease\s+(?P<resource>\w+)\s+(?P<name>\w+)\s+to\s+(?P<replicas>\d+)\s+replicas?',
                r'scale\s+(?P<resource>\w+)\s+(?P<name>\w+)\s+by\s+(?P<change>[+-]\d+)'
            ],
            'get': [
                r'get\s+(?P<resource>\w+)',
                r'show\s+(?P<resource>\w+)',
                r'list\s+(?P<resource>\w+)',
                r'describe\s+(?P<resource>\w+)\s+(?P<name>\w+)'
            ],
            'restart': [
                r'restart\s+(?P<resource>\w+)\s+(?P<name>\w+)',
                r'redeploy\s+(?P<resource>\w+)\s+(?P<name>\w+)',
                r'rollout\s+restart\s+(?P<resource>\w+)\s+(?P<name>\w+)'
            ],
            'logs': [
                r'show\s+logs?\s+for\s+(?P<resource>\w+)\s+(?P<name>\w+)',
                r'view\s+logs?\s+of\s+(?P<resource>\w+)\s+(?P<name>\w+)',
                r'get\s+logs?\s+from\s+(?P<resource>\w+)\s+(?P<name>\w+)'
            ]
        }
        
        # Try to match command to patterns
        for operation, regex_list in patterns.items():
            for pattern in regex_list:
                match = re.search(pattern, command)
                if match:
                    result = {'operation': operation}
                    result.update(match.groupdict())
                    
                    # Handle special cases
                    if operation == 'scale' and 'change' in result:
                        # Calculate new replica count based on change
                        current_replicas = self._get_current_replicas(result['resource'], result['name'])
                        if current_replicas is not None:
                            new_replicas = current_replicas + int(result['change'])
                            result['replicas'] = max(0, new_replicas)
                            del result['change']
                    
                    return result
        
        # If no pattern matched, return generic command
        return {'operation': 'unknown', 'raw_command': command}
    
    def _get_current_replicas(self, resource_type: str, resource_name: str) -> Optional[int]:
        """Get current replica count for a resource"""
        if not self.kubectl_available:
            return None
            
        try:
            cmd = f"kubectl get {resource_type} {resource_name} -o jsonpath='{{.spec.replicas}}'"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                try:
                    return int(result.stdout.strip())
                except ValueError:
                    return None
            else:
                self.logger.error(f"Failed to get current replicas: {result.stderr}")
                return None
        except Exception as e:
            self.logger.error(f"Error getting current replicas: {str(e)}")
            return None
    
    def execute_command(self, parsed_command: Dict[str, Any], namespace: str = "todo-app") -> Dict[str, Any]:
        """
        Execute the parsed command on the Kubernetes cluster
        
        Args:
            parsed_command: Parsed command dictionary
            namespace: Kubernetes namespace to operate in
            
        Returns:
            Dictionary with execution result
        """
        if not self.kubectl_available:
            return {
                'success': False,
                'error': 'kubectl is not available',
                'output': ''
            }
        
        operation = parsed_command.get('operation')
        
        try:
            if operation == 'scale':
                resource = parsed_command.get('resource')
                name = parsed_command.get('name')
                replicas = parsed_command.get('replicas')
                
                if not all([resource, name, replicas]):
                    return {
                        'success': False,
                        'error': 'Missing required parameters for scale operation',
                        'output': ''
                    }
                
                cmd = f"kubectl scale {resource}/{name} --replicas={replicas} -n {namespace}"
                result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    return {
                        'success': True,
                        'output': result.stdout,
                        'command': cmd
                    }
                else:
                    return {
                        'success': False,
                        'error': result.stderr,
                        'output': result.stdout,
                        'command': cmd
                    }
            
            elif operation == 'get':
                resource = parsed_command.get('resource')
                name = parsed_command.get('name', '')
                
                if name:
                    cmd = f"kubectl get {resource} {name} -n {namespace} -o yaml"
                else:
                    cmd = f"kubectl get {resource} -n {namespace} -o wide"
                
                result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    return {
                        'success': True,
                        'output': result.stdout,
                        'command': cmd
                    }
                else:
                    return {
                        'success': False,
                        'error': result.stderr,
                        'output': result.stdout,
                        'command': cmd
                    }
            
            elif operation == 'restart':
                resource = parsed_command.get('resource')
                name = parsed_command.get('name')
                
                if not all([resource, name]):
                    return {
                        'success': False,
                        'error': 'Missing required parameters for restart operation',
                        'output': ''
                    }
                
                cmd = f"kubectl rollout restart {resource}/{name} -n {namespace}"
                result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    return {
                        'success': True,
                        'output': result.stdout,
                        'command': cmd
                    }
                else:
                    return {
                        'success': False,
                        'error': result.stderr,
                        'output': result.stdout,
                        'command': cmd
                    }
            
            elif operation == 'logs':
                resource = parsed_command.get('resource')
                name = parsed_command.get('name')
                
                if not all([resource, name]):
                    return {
                        'success': False,
                        'error': 'Missing required parameters for logs operation',
                        'output': ''
                    }
                
                # For logs, we need to handle pods differently
                if resource == 'pod':
                    cmd = f"kubectl logs {name} -n {namespace} --tail=100"
                else:
                    # For deployments, get logs from pods in the deployment
                    cmd = f"kubectl logs -l app={name} -n {namespace} --tail=100"
                
                result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    return {
                        'success': True,
                        'output': result.stdout,
                        'command': cmd
                    }
                else:
                    return {
                        'success': False,
                        'error': result.stderr,
                        'output': result.stdout,
                        'command': cmd
                    }
            
            else:
                return {
                    'success': False,
                    'error': f'Unsupported operation: {operation}',
                    'output': ''
                }
        
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': 'Command timed out',
                'output': ''
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'output': ''
            }

    def scale_frontend(self, replicas: int) -> Dict[str, Any]:
        """
        Scale the frontend deployment to the specified number of replicas

        Args:
            replicas: Number of replicas to scale to

        Returns:
            Dictionary with execution result
        """
        min_replicas = self.config.get('scaling_rules', {}).get('min_replicas', {}).get('frontend', 1)
        max_replicas = self.config.get('scaling_rules', {}).get('max_replicas', {}).get('frontend', 10)

        # Validate replica count
        replicas = max(min_replicas, min(replicas, max_replicas))

        return self.scale_deployment('frontend-deployment', replicas)

    def scale_backend(self, replicas: int) -> Dict[str, Any]:
        """
        Scale the backend deployment to the specified number of replicas

        Args:
            replicas: Number of replicas to scale to

        Returns:
            Dictionary with execution result
        """
        min_replicas = self.config.get('scaling_rules', {}).get('min_replicas', {}).get('backend', 1)
        max_replicas = self.config.get('scaling_rules', {}).get('max_replicas', {}).get('backend', 10)

        # Validate replica count
        replicas = max(min_replicas, min(replicas, max_replicas))

        return self.scale_deployment('backend-deployment', replicas)

    def scale_deployment(self, deployment_name: str, replicas: int) -> Dict[str, Any]:
        """
        Scale a specific deployment to the specified number of replicas

        Args:
            deployment_name: Name of the deployment to scale
            replicas: Number of replicas to scale to

        Returns:
            Dictionary with execution result
        """
        if not self.kubectl_available:
            return {
                'success': False,
                'error': 'kubectl is not available',
                'output': ''
            }

        try:
            cmd = f"kubectl scale deployment/{deployment_name} --replicas={replicas} -n {self.namespace}"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)

            if result.returncode == 0:
                self.logger.info(f"Successfully scaled {deployment_name} to {replicas} replicas")
                return {
                    'success': True,
                    'output': result.stdout,
                    'command': cmd,
                    'deployment': deployment_name,
                    'target_replicas': replicas
                }
            else:
                self.logger.error(f"Failed to scale {deployment_name}: {result.stderr}")
                return {
                    'success': False,
                    'error': result.stderr,
                    'output': result.stdout,
                    'command': cmd,
                    'deployment': deployment_name,
                    'target_replicas': replicas
                }
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': 'Command timed out',
                'output': '',
                'deployment': deployment_name,
                'target_replicas': replicas
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'output': '',
                'deployment': deployment_name,
                'target_replicas': replicas
            }

    def get_current_replicas(self, deployment_name: str) -> Optional[int]:
        """
        Get the current replica count for a deployment

        Args:
            deployment_name: Name of the deployment

        Returns:
            Current replica count or None if error
        """
        if not self.kubectl_available:
            return None

        try:
            cmd = f"kubectl get deployment {deployment_name} -n {self.namespace} -o jsonpath='{{.spec.replicas}}'"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                try:
                    return int(result.stdout.strip())
                except ValueError:
                    return None
            else:
                self.logger.error(f"Failed to get current replicas for {deployment_name}: {result.stderr}")
                return None
        except Exception as e:
            self.logger.error(f"Error getting current replicas for {deployment_name}: {str(e)}")
            return None

    def process_natural_language_command(self, command: str, namespace: str = None) -> Dict[str, Any]:
        """
        Process a natural language command end-to-end

        Args:
            command: Natural language command string
            namespace: Kubernetes namespace to operate in (optional, uses default if not provided)

        Returns:
            Dictionary with processing result
        """
        if namespace is None:
            namespace = self.namespace

        self.logger.info(f"Processing command: {command}")

        # Parse the command
        parsed_command = self.parse_natural_language_command(command)
        self.logger.info(f"Parsed command: {parsed_command}")

        # Execute the command
        result = self.execute_command(parsed_command, namespace)
        result['parsed_command'] = parsed_command

        # Log the action
        self.log_action(command, parsed_command, result)

        return result
    
    def log_action(self, original_command: str, parsed_command: Dict[str, Any], result: Dict[str, Any]):
        """
        Log the AI operator action for audit trail
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'original_command': original_command,
            'parsed_command': parsed_command,
            'result': {
                'success': result.get('success'),
                'error': result.get('error'),
                'command_executed': result.get('command')
            }
        }
        
        # Write to log file
        log_dir = os.path.join(os.path.dirname(__file__), 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, f"ai_operator_{datetime.now().strftime('%Y%m%d')}.log")
        
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
        
        self.logger.info(f"Action logged to {log_file}")


# Example usage
if __name__ == "__main__":
    operator = AIDevOpsOperator()
    
    # Test commands
    test_commands = [
        "scale deployment frontend-deployment to 5 replicas",
        "set backend-deployment replicas to 3",
        "increase frontend-deployment by +2",
        "get pods",
        "show logs of backend-deployment"
    ]
    
    for cmd in test_commands:
        print(f"\nTesting command: {cmd}")
        result = operator.process_natural_language_command(cmd)
        print(f"Result: {result}")