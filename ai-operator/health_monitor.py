"""
AI-Powered Cluster Health Monitoring System
Monitors cluster health and provides AI-driven insights
"""

import os
import json
import logging
import subprocess
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

import requests


class HealthStatus(Enum):
    """Enumeration for health status levels"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class HealthMetric:
    """Data class for health metrics"""
    name: str
    value: float
    threshold: float
    unit: str
    status: HealthStatus


@dataclass
class HealthReport:
    """Data class for health reports"""
    timestamp: datetime
    cluster_status: HealthStatus
    metrics: List[HealthMetric]
    issues: List[str]
    recommendations: List[str]


class AIHealthMonitor:
    """
    AI-Powered Cluster Health Monitoring System
    Monitors cluster health and provides AI-driven insights and recommendations
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        self.namespace = self.config.get('cluster_config', {}).get('namespace', 'todo-app')
        self.monitoring_enabled = self.config.get('monitoring', {}).get('enabled', True)
        
        # Thresholds for health checks
        self.cpu_threshold_high = self.config.get('scaling_rules', {}).get('cpu_threshold_high', 80)
        self.cpu_threshold_low = self.config.get('scaling_rules', {}).get('cpu_threshold_low', 30)
        self.memory_threshold_high = self.config.get('scaling_rules', {}).get('memory_threshold_high', 85)
        self.memory_threshold_low = self.config.get('scaling_rules', {}).get('memory_threshold_low', 25)
    
    def _setup_logger(self):
        """Setup logger for the health monitor"""
        logger = logging.getLogger('AIHealthMonitor')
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
                "monitoring": {
                    "enabled": True,
                    "metrics_endpoint": "/metrics",
                    "scrape_interval": 30
                },
                "scaling_rules": {
                    "cpu_threshold_high": 80,
                    "cpu_threshold_low": 30,
                    "memory_threshold_high": 85,
                    "memory_threshold_low": 25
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
                "scaling_rules": {
                    "cpu_threshold_high": 80,
                    "cpu_threshold_low": 30,
                    "memory_threshold_high": 85,
                    "memory_threshold_low": 25
                }
            }
    
    def collect_metrics(self) -> Dict[str, Any]:
        """
        Collect cluster metrics from kubectl and other sources
        
        Returns:
            Dictionary containing collected metrics
        """
        metrics = {}
        
        try:
            # Get node metrics
            node_metrics = self._get_node_metrics()
            metrics['nodes'] = node_metrics
            
            # Get pod metrics
            pod_metrics = self._get_pod_metrics()
            metrics['pods'] = pod_metrics
            
            # Get deployment metrics
            deployment_metrics = self._get_deployment_metrics()
            metrics['deployments'] = deployment_metrics
            
            # Get resource usage
            resource_usage = self._get_resource_usage()
            metrics['resources'] = resource_usage
            
        except Exception as e:
            self.logger.error(f"Error collecting metrics: {str(e)}")
        
        return metrics
    
    def _get_node_metrics(self) -> List[Dict[str, Any]]:
        """Get node metrics from kubectl top nodes"""
        try:
            result = subprocess.run([
                'kubectl', 'top', 'nodes', '--no-headers'
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode != 0:
                self.logger.error(f"Error getting node metrics: {result.stderr}")
                return []
            
            nodes = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                    
                parts = line.split()
                if len(parts) >= 3:
                    node_info = {
                        'name': parts[0],
                        'cpu_usage': self._parse_resource(parts[1]),
                        'cpu_capacity': self._parse_resource(parts[2]),
                        'memory_usage': self._parse_resource(parts[3]),
                        'memory_capacity': self._parse_resource(parts[4])
                    }
                    nodes.append(node_info)
            
            return nodes
        except Exception as e:
            self.logger.error(f"Error getting node metrics: {str(e)}")
            return []
    
    def _get_pod_metrics(self) -> List[Dict[str, Any]]:
        """Get pod metrics from kubectl top pods"""
        try:
            result = subprocess.run([
                'kubectl', 'top', 'pods', '-n', self.namespace, '--no-headers'
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode != 0:
                self.logger.error(f"Error getting pod metrics: {result.stderr}")
                return []
            
            pods = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                    
                parts = line.split()
                if len(parts) >= 3:
                    pod_info = {
                        'name': parts[0],
                        'cpu_usage': self._parse_resource(parts[1]),
                        'memory_usage': self._parse_resource(parts[2])
                    }
                    pods.append(pod_info)
            
            return pods
        except Exception as e:
            self.logger.error(f"Error getting pod metrics: {str(e)}")
            return []
    
    def _get_deployment_metrics(self) -> List[Dict[str, Any]]:
        """Get deployment status and replica counts"""
        try:
            result = subprocess.run([
                'kubectl', 'get', 'deployments', '-n', self.namespace, '-o', 'json'
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode != 0:
                self.logger.error(f"Error getting deployment metrics: {result.stderr}")
                return []
            
            deployments_json = json.loads(result.stdout)
            deployments = []
            
            for item in deployments_json.get('items', []):
                metadata = item.get('metadata', {})
                spec = item.get('spec', {})
                status = item.get('status', {})
                
                deployment_info = {
                    'name': metadata.get('name'),
                    'desired_replicas': spec.get('replicas', 0),
                    'current_replicas': status.get('replicas', 0),
                    'updated_replicas': status.get('updatedReplicas', 0),
                    'available_replicas': status.get('availableReplicas', 0),
                    'ready_replicas': status.get('readyReplicas', 0)
                }
                deployments.append(deployment_info)
            
            return deployments
        except Exception as e:
            self.logger.error(f"Error getting deployment metrics: {str(e)}")
            return []
    
    def _get_resource_usage(self) -> Dict[str, Any]:
        """Get overall resource usage for the namespace"""
        try:
            # Get resource quotas if available
            result = subprocess.run([
                'kubectl', 'describe', 'resourcequota', '-n', self.namespace
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode != 0:
                # Resource quota might not be set up
                return {'error': result.stderr}
            
            # Parse resource quota information
            lines = result.stdout.split('\n')
            quota_info = {}
            
            for line in lines:
                if ':' in line:
                    parts = line.split(':')
                    key = parts[0].strip()
                    value = ':'.join(parts[1:]).strip()
                    quota_info[key] = value
            
            return quota_info
        except Exception as e:
            self.logger.error(f"Error getting resource usage: {str(e)}")
            return {'error': str(e)}
    
    def _parse_resource(self, resource_str: str) -> float:
        """Parse resource string (e.g., '123m', '456Mi') to float value"""
        if not resource_str:
            return 0.0
        
        # Handle CPU (millicores)
        if resource_str.endswith('m'):
            return float(resource_str[:-1]) / 1000.0
        
        # Handle Memory (Mi, Gi, etc.)
        if resource_str.endswith('Mi'):
            return float(resource_str[:-2]) * 1024 * 1024
        elif resource_str.endswith('Gi'):
            return float(resource_str[:-2]) * 1024 * 1024 * 1024
        elif resource_str.endswith('Ki'):
            return float(resource_str[:-2]) * 1024
        
        # Handle plain numbers
        try:
            return float(resource_str)
        except ValueError:
            return 0.0
    
    def analyze_health(self, metrics: Dict[str, Any]) -> HealthReport:
        """
        Analyze collected metrics and generate health report
        
        Args:
            metrics: Dictionary of collected metrics
            
        Returns:
            HealthReport object with analysis results
        """
        timestamp = datetime.now()
        issues = []
        recommendations = []
        health_metrics = []
        
        # Analyze node metrics
        node_issues, node_recommendations, node_health_metrics = self._analyze_node_health(metrics.get('nodes', []))
        issues.extend(node_issues)
        recommendations.extend(node_recommendations)
        health_metrics.extend(node_health_metrics)
        
        # Analyze pod metrics
        pod_issues, pod_recommendations, pod_health_metrics = self._analyze_pod_health(metrics.get('pods', []))
        issues.extend(pod_issues)
        recommendations.extend(pod_recommendations)
        health_metrics.extend(pod_health_metrics)
        
        # Analyze deployment metrics
        deploy_issues, deploy_recommendations, deploy_health_metrics = self._analyze_deployment_health(
            metrics.get('deployments', [])
        )
        issues.extend(deploy_issues)
        recommendations.extend(deploy_recommendations)
        health_metrics.extend(deploy_health_metrics)
        
        # Determine overall cluster status
        cluster_status = self._determine_cluster_status(issues)
        
        return HealthReport(
            timestamp=timestamp,
            cluster_status=cluster_status,
            metrics=health_metrics,
            issues=issues,
            recommendations=recommendations
        )
    
    def _analyze_node_health(self, nodes: List[Dict[str, Any]]) -> tuple:
        """Analyze node health metrics"""
        issues = []
        recommendations = []
        health_metrics = []
        
        for node in nodes:
            # Calculate CPU usage percentage
            if node.get('cpu_capacity') and node['cpu_capacity'] > 0:
                cpu_percent = (node['cpu_usage'] / node['cpu_capacity']) * 100
                health_metrics.append(HealthMetric(
                    name=f"node_cpu_usage_{node['name']}",
                    value=cpu_percent,
                    threshold=self.cpu_threshold_high,
                    unit="% CPU",
                    status=HealthStatus.CRITICAL if cpu_percent > self.cpu_threshold_high 
                           else HealthStatus.WARNING if cpu_percent > self.cpu_threshold_low 
                           else HealthStatus.HEALTHY
                ))
                
                if cpu_percent > self.cpu_threshold_high:
                    issues.append(f"High CPU usage on node {node['name']}: {cpu_percent:.2f}%")
                    recommendations.append(f"Consider scaling up deployments or adding more nodes")
                elif cpu_percent < self.cpu_threshold_low:
                    recommendations.append(f"Node {node['name']} has low CPU usage ({cpu_percent:.2f}%), "
                                         f"consider scaling down if possible")
            
            # Calculate memory usage percentage
            if node.get('memory_capacity') and node['memory_capacity'] > 0:
                memory_percent = (node['memory_usage'] / node['memory_capacity']) * 100
                health_metrics.append(HealthMetric(
                    name=f"node_memory_usage_{node['name']}",
                    value=memory_percent,
                    threshold=self.memory_threshold_high,
                    unit="% Memory",
                    status=HealthStatus.CRITICAL if memory_percent > self.memory_threshold_high 
                           else HealthStatus.WARNING if memory_percent > self.memory_threshold_low 
                           else HealthStatus.HEALTHY
                ))
                
                if memory_percent > self.memory_threshold_high:
                    issues.append(f"High memory usage on node {node['name']}: {memory_percent:.2f}%")
                    recommendations.append(f"Check for memory leaks or increase memory limits")
                elif memory_percent < self.memory_threshold_low:
                    recommendations.append(f"Node {node['name']} has low memory usage ({memory_percent:.2f}%), "
                                         f"consider optimizing resource allocation")
        
        return issues, recommendations, health_metrics
    
    def _analyze_pod_health(self, pods: List[Dict[str, Any]]) -> tuple:
        """Analyze pod health metrics"""
        issues = []
        recommendations = []
        health_metrics = []
        
        for pod in pods:
            # For now, we'll focus on memory usage as an example
            # In a real system, you'd need to get the memory limits from the pod spec
            # For simplicity, we'll assume a standard limit
            memory_limit = 256 * 1024 * 1024  # 256 MiB in bytes
            if pod.get('memory_usage') and memory_limit > 0:
                memory_percent = (pod['memory_usage'] / memory_limit) * 100
                health_metrics.append(HealthMetric(
                    name=f"pod_memory_usage_{pod['name']}",
                    value=memory_percent,
                    threshold=self.memory_threshold_high,
                    unit="% Memory",
                    status=HealthStatus.CRITICAL if memory_percent > self.memory_threshold_high 
                           else HealthStatus.WARNING if memory_percent > self.memory_threshold_low 
                           else HealthStatus.HEALTHY
                ))
                
                if memory_percent > self.memory_threshold_high:
                    issues.append(f"High memory usage in pod {pod['name']}: {memory_percent:.2f}%")
                    recommendations.append(f"Check pod {pod['name']} for memory issues")
        
        return issues, recommendations, health_metrics
    
    def _analyze_deployment_health(self, deployments: List[Dict[str, Any]]) -> tuple:
        """Analyze deployment health metrics"""
        issues = []
        recommendations = []
        health_metrics = []
        
        for deploy in deployments:
            name = deploy.get('name', 'unknown')
            
            # Check if desired replicas match available replicas
            desired = deploy.get('desired_replicas', 0)
            available = deploy.get('available_replicas', 0)
            
            if desired > 0 and available < desired:
                issues.append(f"Deployment {name} has {available} available replicas out of {desired} desired")
                recommendations.append(f"Scale deployment {name} to meet desired replica count")
            
            # Check if updated replicas match desired
            updated = deploy.get('updated_replicas', 0)
            if desired > 0 and updated < desired:
                issues.append(f"Deployment {name} has {updated} updated replicas out of {desired} desired")
                recommendations.append(f"Rollout deployment {name} to update all replicas")
        
        return issues, recommendations, health_metrics
    
    def _determine_cluster_status(self, issues: List[str]) -> HealthStatus:
        """Determine overall cluster health status based on issues"""
        critical_count = sum(1 for issue in issues if 'high' in issue.lower() or 'critical' in issue.lower())
        warning_count = len(issues) - critical_count
        
        if critical_count > 0:
            return HealthStatus.CRITICAL
        elif warning_count > 0:
            return HealthStatus.WARNING
        else:
            return HealthStatus.HEALTHY
    
    def generate_ai_recommendations(self, health_report: HealthReport) -> List[str]:
        """
        Generate AI-based optimization recommendations based on health report
        
        Args:
            health_report: HealthReport object with current cluster status
            
        Returns:
            List of AI-generated recommendations
        """
        ai_recommendations = []
        
        # Generate scaling recommendations based on metrics
        for metric in health_report.metrics:
            if 'cpu' in metric.name and metric.status == HealthStatus.CRITICAL:
                if 'frontend' in metric.name:
                    ai_recommendations.append(f"Increase frontend replicas due to high CPU usage: {metric.value:.2f}%")
                elif 'backend' in metric.name:
                    ai_recommendations.append(f"Increase backend replicas due to high CPU usage: {metric.value:.2f}%")
            elif 'cpu' in metric.name and metric.status == HealthStatus.WARNING:
                if 'frontend' in metric.name:
                    ai_recommendations.append(f"Monitor frontend CPU usage: {metric.value:.2f}%")
                elif 'backend' in metric.name:
                    ai_recommendations.append(f"Monitor backend CPU usage: {metric.value:.2f}%")
        
        # Add recommendations based on deployment status
        for issue in health_report.issues:
            if 'available replicas' in issue:
                # Extract deployment name from issue
                parts = issue.split()
                for part in parts:
                    if 'deployment' in part.lower():
                        deploy_name = part.replace(',', '').replace('.', '')
                        if 'frontend' in deploy_name.lower():
                            ai_recommendations.append(f"Scale frontend deployment to fix replica mismatch")
                        elif 'backend' in deploy_name.lower():
                            ai_recommendations.append(f"Scale backend deployment to fix replica mismatch")
        
        # Combine with existing recommendations
        all_recommendations = list(set(health_report.recommendations + ai_recommendations))
        
        return all_recommendations
    
    def run_health_check(self) -> HealthReport:
        """
        Run a complete health check cycle
        
        Returns:
            HealthReport object with analysis results
        """
        self.logger.info("Starting health check...")
        
        # Collect metrics
        metrics = self.collect_metrics()
        
        # Analyze health
        health_report = self.analyze_health(metrics)
        
        # Generate AI recommendations
        ai_recommendations = self.generate_ai_recommendations(health_report)
        health_report.recommendations = ai_recommendations
        
        self.logger.info(f"Health check completed. Status: {health_report.cluster_status.value}")
        
        return health_report
    
    def continuously_monitor(self, interval: int = 30):
        """
        Continuously monitor cluster health at specified intervals
        
        Args:
            interval: Time interval between health checks in seconds
        """
        if not self.monitoring_enabled:
            self.logger.warning("Monitoring is disabled in configuration")
            return
        
        self.logger.info(f"Starting continuous monitoring (interval: {interval}s)")
        
        try:
            while True:
                health_report = self.run_health_check()
                
                # Log the health status
                self.logger.info(f"Cluster health: {health_report.cluster_status.value}")
                
                # Print recommendations if any
                if health_report.recommendations:
                    self.logger.info("Recommendations:")
                    for rec in health_report.recommendations:
                        self.logger.info(f"  - {rec}")
                
                # Wait for the specified interval
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error during monitoring: {str(e)}")


# Example usage
if __name__ == "__main__":
    monitor = AIHealthMonitor()
    
    # Run a single health check
    print("Running single health check...")
    report = monitor.run_health_check()
    
    print(f"Cluster Status: {report.cluster_status.value}")
    print(f"Issues Found: {len(report.issues)}")
    print(f"Recommendations: {len(report.recommendations)}")
    
    if report.issues:
        print("\nIssues:")
        for issue in report.issues:
            print(f"  - {issue}")
    
    if report.recommendations:
        print("\nRecommendations:")
        for rec in report.recommendations:
            print(f"  - {rec}")