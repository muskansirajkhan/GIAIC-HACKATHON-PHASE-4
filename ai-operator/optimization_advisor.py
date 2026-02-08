"""
AI-Based Optimization Recommendations System
Analyzes cluster metrics and provides intelligent optimization recommendations
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .health_monitor import AIHealthMonitor, HealthReport


@dataclass
class OptimizationRecommendation:
    """Data class for optimization recommendations"""
    id: str
    title: str
    description: str
    priority: str  # 'high', 'medium', 'low'
    category: str  # 'scaling', 'resource', 'configuration', 'performance'
    estimated_impact: str  # 'high', 'medium', 'low'
    implementation_steps: List[str]
    created_at: datetime


class AIOptimizationAdvisor:
    """
    AI-Based Optimization Recommendations System
    Analyzes cluster metrics and provides intelligent optimization recommendations
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        self.health_monitor = AIHealthMonitor(config_path)
        self.namespace = self.config.get('cluster_config', {}).get('namespace', 'todo-app')
        
        # Historical data for trend analysis
        self.historical_reports = []
        self.max_history = 10  # Keep last 10 reports
    
    def _setup_logger(self):
        """Setup logger for the optimization advisor"""
        logger = logging.getLogger('AIOptimizationAdvisor')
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
                "scaling_rules": {
                    "cpu_threshold_high": 80,
                    "cpu_threshold_low": 30,
                    "memory_threshold_high": 85,
                    "memory_threshold_low": 25,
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
                    "cpu_threshold_high": 80,
                    "cpu_threshold_low": 30,
                    "memory_threshold_high": 85,
                    "memory_threshold_low": 25,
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
    
    def analyze_and_recommend(self) -> List[OptimizationRecommendation]:
        """
        Perform analysis and generate optimization recommendations
        
        Returns:
            List of optimization recommendations
        """
        # Run health check to get current metrics
        health_report = self.health_monitor.run_health_check()
        
        # Store report for historical analysis
        self._add_to_history(health_report)
        
        # Generate recommendations based on current state
        recommendations = []
        recommendations.extend(self._generate_scaling_recommendations(health_report))
        recommendations.extend(self._generate_resource_recommendations(health_report))
        recommendations.extend(self._generate_performance_recommendations(health_report))
        recommendations.extend(self._generate_trend_based_recommendations())
        
        # Sort recommendations by priority
        recommendations.sort(key=lambda x: self._priority_score(x.priority), reverse=True)
        
        return recommendations
    
    def _add_to_history(self, report: HealthReport):
        """Add health report to historical data"""
        self.historical_reports.append(report)
        
        # Keep only the most recent reports
        if len(self.historical_reports) > self.max_history:
            self.historical_reports = self.historical_reports[-self.max_history:]
    
    def _priority_score(self, priority: str) -> int:
        """Convert priority string to numeric score for sorting"""
        scores = {
            'high': 3,
            'medium': 2,
            'low': 1
        }
        return scores.get(priority, 0)
    
    def _generate_scaling_recommendations(self, report: HealthReport) -> List[OptimizationRecommendation]:
        """Generate scaling-related recommendations"""
        recommendations = []
        
        # Check for high resource usage indicating need for scaling up
        for metric in report.metrics:
            if 'cpu' in metric.name or 'memory' in metric.name:
                if metric.status == 'critical' and metric.value > metric.threshold:
                    if 'frontend' in metric.name:
                        rec_id = f"scale_frontend_up_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title="Scale Up Frontend Deployment",
                            description=f"The frontend deployment is experiencing high {metric.name.split('_')[1]} usage "
                                       f"({metric.value:.2f}%). Consider increasing the number of replicas.",
                            priority="high",
                            category="scaling",
                            estimated_impact="high",
                            implementation_steps=[
                                f"Scale frontend deployment to more replicas",
                                "Monitor the effect on resource usage",
                                "Adjust as needed based on observed metrics"
                            ],
                            created_at=report.timestamp
                        ))
                    elif 'backend' in metric.name:
                        rec_id = f"scale_backend_up_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title="Scale Up Backend Deployment",
                            description=f"The backend deployment is experiencing high {metric.name.split('_')[1]} usage "
                                       f"({metric.value:.2f}%). Consider increasing the number of replicas.",
                            priority="high",
                            category="scaling",
                            estimated_impact="high",
                            implementation_steps=[
                                f"Scale backend deployment to more replicas",
                                "Monitor the effect on resource usage",
                                "Adjust as needed based on observed metrics"
                            ],
                            created_at=report.timestamp
                        ))
        
        # Check for low resource usage indicating potential for scaling down
        for metric in report.metrics:
            if 'cpu' in metric.name or 'memory' in metric.name:
                if metric.status == 'healthy' and metric.value < self.config.get('scaling_rules', {}).get('cpu_threshold_low', 30):
                    if 'frontend' in metric.name:
                        rec_id = f"scale_frontend_down_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title="Consider Scaling Down Frontend Deployment",
                            description=f"The frontend deployment has low {metric.name.split('_')[1]} usage "
                                       f"({metric.value:.2f}%). Consider reducing the number of replicas to save resources.",
                            priority="medium",
                            category="scaling",
                            estimated_impact="medium",
                            implementation_steps=[
                                f"Evaluate if fewer replicas would still meet demand",
                                "Scale down gradually to avoid performance issues",
                                "Monitor performance after scaling down"
                            ],
                            created_at=report.timestamp
                        ))
                    elif 'backend' in metric.name:
                        rec_id = f"scale_backend_down_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title="Consider Scaling Down Backend Deployment",
                            description=f"The backend deployment has low {metric.name.split('_')[1]} usage "
                                       f"({metric.value:.2f}%). Consider reducing the number of replicas to save resources.",
                            priority="medium",
                            category="scaling",
                            estimated_impact="medium",
                            implementation_steps=[
                                f"Evaluate if fewer replicas would still meet demand",
                                "Scale down gradually to avoid performance issues",
                                "Monitor performance after scaling down"
                            ],
                            created_at=report.timestamp
                        ))
        
        return recommendations
    
    def _generate_resource_recommendations(self, report: HealthReport) -> List[OptimizationRecommendation]:
        """Generate resource allocation recommendations"""
        recommendations = []
        
        # Check for pods with high memory usage that might need more resources
        for issue in report.issues:
            if 'high memory usage' in issue.lower():
                # Extract pod name
                parts = issue.split()
                for i, part in enumerate(parts):
                    if 'pod' in part.lower() and i + 1 < len(parts):
                        pod_name = parts[i + 1]
                        rec_id = f"adjust_resources_{pod_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title=f"Adjust Resource Limits for Pod {pod_name}",
                            description=f"Pod {pod_name} is experiencing high memory usage. "
                                       f"Consider adjusting its resource limits and requests.",
                            priority="high",
                            category="resource",
                            estimated_impact="high",
                            implementation_steps=[
                                f"Review the resource limits and requests for pod {pod_name}",
                                "Increase memory limits if needed",
                                "Consider optimizing the application code for memory efficiency"
                            ],
                            created_at=report.timestamp
                        ))
        
        # Check for deployments with mismatched replicas
        for issue in report.issues:
            if 'available replicas' in issue:
                # Extract deployment name
                parts = issue.split()
                for part in parts:
                    if 'deployment' in part.lower():
                        deploy_name = part.replace(',', '').replace('.', '')
                        rec_id = f"fix_replica_mismatch_{deploy_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        
                        recommendations.append(OptimizationRecommendation(
                            id=rec_id,
                            title=f"Fix Replica Mismatch for {deploy_name}",
                            description=f"Deployment {deploy_name} has mismatched replica counts. "
                                       f"This could indicate deployment issues.",
                            priority="high",
                            category="configuration",
                            estimated_impact="high",
                            implementation_steps=[
                                f"Check the deployment status: kubectl describe deployment {deploy_name} -n {self.namespace}",
                                f"Rollback or fix the deployment as needed",
                                f"Verify that all pods are running properly"
                            ],
                            created_at=report.timestamp
                        ))
        
        return recommendations
    
    def _generate_performance_recommendations(self, report: HealthReport) -> List[OptimizationRecommendation]:
        """Generate performance optimization recommendations"""
        recommendations = []
        
        # Look for patterns that suggest performance improvements
        if report.cluster_status == 'warning' or report.cluster_status == 'critical':
            rec_id = f"performance_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            recommendations.append(OptimizationRecommendation(
                id=rec_id,
                title="Comprehensive Performance Review Needed",
                description="The cluster is experiencing performance issues. A comprehensive review "
                           "of configurations, resource allocations, and application performance is recommended.",
                priority="high",
                category="performance",
                estimated_impact="high",
                implementation_steps=[
                    "Review application logs for performance bottlenecks",
                    "Analyze database queries and optimize slow ones",
                    "Check network latency between services",
                    "Review and optimize container resource requests and limits"
                ],
                created_at=report.timestamp
            ))
        
        return recommendations
    
    def _generate_trend_based_recommendations(self) -> List[OptimizationRecommendation]:
        """Generate recommendations based on historical trends"""
        if len(self.historical_reports) < 2:
            return []  # Need at least 2 reports to identify trends
        
        recommendations = []
        
        # Analyze trends in resource usage over time
        cpu_trends = self._analyze_cpu_trends()
        memory_trends = self._analyze_memory_trends()
        
        # Add recommendations based on trends
        for trend in cpu_trends:
            if trend['direction'] == 'increasing' and trend['rate'] > 0.1:  # Increasing more than 10% per check
                rec_id = f"cpu_trend_{trend['component']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                recommendations.append(OptimizationRecommendation(
                    id=rec_id,
                    title=f"CPU Usage Trend Alert for {trend['component']}",
                    description=f"CPU usage for {trend['component']} has been increasing consistently. "
                               f"Predicted to reach critical levels soon.",
                    priority="high",
                    category="scaling",
                    estimated_impact="high",
                    implementation_steps=[
                        f"Scale {trend['component']} deployment proactively",
                        "Investigate the cause of increasing CPU usage",
                        "Consider optimizing the application code"
                    ],
                    created_at=datetime.now()
                ))
        
        for trend in memory_trends:
            if trend['direction'] == 'increasing' and trend['rate'] > 0.1:  # Increasing more than 10% per check
                rec_id = f"memory_trend_{trend['component']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                recommendations.append(OptimizationRecommendation(
                    id=rec_id,
                    title=f"Memory Usage Trend Alert for {trend['component']}",
                    description=f"Memory usage for {trend['component']} has been increasing consistently. "
                               f"Potential memory leak or growing resource needs.",
                    priority="high",
                    category="resource",
                    estimated_impact="high",
                    implementation_steps=[
                        f"Monitor {trend['component']} for memory leaks",
                        "Consider increasing memory limits temporarily",
                        "Plan for application optimization"
                    ],
                    created_at=datetime.now()
                ))
        
        return recommendations
    
    def _analyze_cpu_trends(self) -> List[Dict[str, Any]]:
        """Analyze CPU usage trends over time"""
        trends = []
        
        if len(self.historical_reports) < 2:
            return trends
        
        # Group metrics by component (frontend, backend, etc.)
        component_metrics = {}
        for report in self.historical_reports:
            for metric in report.metrics:
                if 'cpu' in metric.name:
                    # Extract component name (frontend, backend, etc.)
                    component = 'unknown'
                    if 'frontend' in metric.name:
                        component = 'frontend'
                    elif 'backend' in metric.name:
                        component = 'backend'
                    elif 'node' in metric.name:
                        component = 'node'
                    
                    if component not in component_metrics:
                        component_metrics[component] = []
                    component_metrics[component].append({
                        'value': metric.value,
                        'timestamp': report.timestamp
                    })
        
        # Calculate trends for each component
        for component, metrics in component_metrics.items():
            if len(metrics) >= 2:
                # Simple linear trend calculation
                first_value = metrics[0]['value']
                last_value = metrics[-1]['value']
                
                if first_value != 0:
                    rate_of_change = (last_value - first_value) / first_value
                    direction = 'increasing' if rate_of_change > 0 else 'decreasing'
                    
                    trends.append({
                        'component': component,
                        'direction': direction,
                        'rate': abs(rate_of_change),
                        'first_value': first_value,
                        'last_value': last_value
                    })
        
        return trends
    
    def _analyze_memory_trends(self) -> List[Dict[str, Any]]:
        """Analyze memory usage trends over time"""
        trends = []
        
        if len(self.historical_reports) < 2:
            return trends
        
        # Group metrics by component (frontend, backend, etc.)
        component_metrics = {}
        for report in self.historical_reports:
            for metric in report.metrics:
                if 'memory' in metric.name:
                    # Extract component name (frontend, backend, etc.)
                    component = 'unknown'
                    if 'frontend' in metric.name:
                        component = 'frontend'
                    elif 'backend' in metric.name:
                        component = 'backend'
                    elif 'node' in metric.name:
                        component = 'node'
                    elif 'pod' in metric.name:
                        component = 'pod'
                    
                    if component not in component_metrics:
                        component_metrics[component] = []
                    component_metrics[component].append({
                        'value': metric.value,
                        'timestamp': report.timestamp
                    })
        
        # Calculate trends for each component
        for component, metrics in component_metrics.items():
            if len(metrics) >= 2:
                # Simple linear trend calculation
                first_value = metrics[0]['value']
                last_value = metrics[-1]['value']
                
                if first_value != 0:
                    rate_of_change = (last_value - first_value) / first_value
                    direction = 'increasing' if rate_of_change > 0 else 'decreasing'
                    
                    trends.append({
                        'component': component,
                        'direction': direction,
                        'rate': abs(rate_of_change),
                        'first_value': first_value,
                        'last_value': last_value
                    })
        
        return trends
    
    def get_optimization_summary(self) -> Dict[str, Any]:
        """
        Get a summary of optimization recommendations
        
        Returns:
            Dictionary with optimization summary
        """
        recommendations = self.analyze_and_recommend()
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_recommendations': len(recommendations),
            'by_priority': {
                'high': len([r for r in recommendations if r.priority == 'high']),
                'medium': len([r for r in recommendations if r.priority == 'medium']),
                'low': len([r for r in recommendations if r.priority == 'low'])
            },
            'by_category': {
                'scaling': len([r for r in recommendations if r.category == 'scaling']),
                'resource': len([r for r in recommendations if r.category == 'resource']),
                'configuration': len([r for r in recommendations if r.category == 'configuration']),
                'performance': len([r for r in recommendations if r.category == 'performance'])
            },
            'top_recommendations': recommendations[:5]  # Top 5 recommendations
        }
        
        return summary


# Example usage
if __name__ == "__main__":
    advisor = AIOptimizationAdvisor()
    
    print("Generating AI-based optimization recommendations...")
    recommendations = advisor.analyze_and_recommend()
    
    print(f"Found {len(recommendations)} recommendations:")
    
    for i, rec in enumerate(recommendations, 1):
        print(f"\n{i}. {rec.title}")
        print(f"   Priority: {rec.priority}")
        print(f"   Category: {rec.category}")
        print(f"   Impact: {rec.estimated_impact}")
        print(f"   Description: {rec.description}")
        print("   Steps:")
        for step in rec.implementation_steps:
            print(f"     - {step}")