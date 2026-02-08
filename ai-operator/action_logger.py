"""
Logging System for AI Recommendations and Actions
Logs all AI operator activities, recommendations, and actions taken
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path


class AIActionLogger:
    """
    Logging system for AI recommendations and actions taken
    """
    
    def __init__(self, log_dir: str = None):
        self.log_dir = log_dir or os.path.join(os.path.dirname(__file__), 'logs')
        os.makedirs(self.log_dir, exist_ok=True)
        
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        """Setup the main logger"""
        logger = logging.getLogger('AIActionLogger')
        logger.setLevel(logging.INFO)
        
        # Create file handler
        log_file = os.path.join(self.log_dir, f"ai_actions_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        return logger
    
    def log_recommendation(self, recommendation: Dict[str, Any], source: str = "optimization_advisor"):
        """
        Log an AI-generated recommendation
        
        Args:
            recommendation: Recommendation object or dict
            source: Source of the recommendation
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'recommendation_generated',
            'source': source,
            'recommendation': recommendation,
            'type': 'recommendation'
        }
        
        self._write_log_entry(log_entry)
        self.logger.info(f"Logged recommendation: {recommendation.get('title', 'Unknown')}")
    
    def log_action_taken(self, action: str, details: Dict[str, Any], result: Dict[str, Any]):
        """
        Log an action taken based on AI recommendation
        
        Args:
            action: Description of the action taken
            details: Additional details about the action
            result: Result of the action
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'action': action,
            'details': details,
            'result': result,
            'type': 'action_taken'
        }
        
        self._write_log_entry(log_entry)
        self.logger.info(f"Logged action taken: {action}")
    
    def log_scaling_event(self, deployment: str, from_replicas: int, to_replicas: int, reason: str = ""):
        """
        Log a scaling event
        
        Args:
            deployment: Name of the deployment being scaled
            from_replicas: Previous replica count
            to_replicas: New replica count
            reason: Reason for scaling
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'scaling_event',
            'deployment': deployment,
            'from_replicas': from_replicas,
            'to_replicas': to_replicas,
            'reason': reason,
            'type': 'scaling'
        }
        
        self._write_log_entry(log_entry)
        self.logger.info(f"Logged scaling event: {deployment} from {from_replicas} to {to_replicas} replicas")
    
    def log_health_check(self, health_report: Dict[str, Any]):
        """
        Log a health check result
        
        Args:
            health_report: Health report from health monitor
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'health_check_completed',
            'health_report': health_report,
            'type': 'health_check'
        }
        
        self._write_log_entry(log_entry)
        self.logger.info(f"Logged health check with status: {health_report.get('cluster_status', 'unknown')}")
    
    def _write_log_entry(self, entry: Dict[str, Any]):
        """
        Write a log entry to the log file
        
        Args:
            entry: Log entry to write
        """
        log_file = os.path.join(self.log_dir, f"ai_actions_{datetime.now().strftime('%Y%m%d')}.jsonl")
        
        with open(log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
    
    def get_recent_logs(self, hours: int = 24) -> List[Dict[str, Any]]:
        """
        Retrieve recent log entries
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            List of recent log entries
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        log_file = os.path.join(self.log_dir, f"ai_actions_{datetime.now().strftime('%Y%m%d')}.jsonl")
        
        if not os.path.exists(log_file):
            return []
        
        recent_logs = []
        with open(log_file, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    entry_time = datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00'))
                    
                    if entry_time >= cutoff_time:
                        recent_logs.append(entry)
                except (json.JSONDecodeError, ValueError):
                    continue
        
        return recent_logs
    
    def generate_audit_report(self) -> Dict[str, Any]:
        """
        Generate an audit report of AI actions
        
        Returns:
            Audit report with statistics
        """
        recent_logs = self.get_recent_logs(hours=24)
        
        stats = {
            'total_entries': len(recent_logs),
            'by_type': {},
            'by_date': {},
            'recent_recommendations': [],
            'recent_actions': []
        }
        
        for log in recent_logs:
            log_type = log.get('type', 'unknown')
            stats['by_type'][log_type] = stats['by_type'].get(log_type, 0) + 1
            
            date_key = datetime.fromisoformat(log['timestamp'].replace('Z', '+00:00')).date().isoformat()
            stats['by_date'][date_key] = stats['by_date'].get(date_key, 0) + 1
            
            if log_type == 'recommendation':
                stats['recent_recommendations'].append(log['recommendation'])
            elif log_type == 'action_taken':
                stats['recent_actions'].append({
                    'action': log['action'],
                    'result': log.get('result', {})
                })
        
        return {
            'generated_at': datetime.utcnow().isoformat(),
            'period_hours': 24,
            'statistics': stats
        }


# Integration with existing modules
def integrate_logging(ai_operator, health_monitor, optimization_advisor):
    """
    Integrate logging with existing AI operator components
    
    Args:
        ai_operator: Instance of AIDevOpsOperator
        health_monitor: Instance of AIHealthMonitor
        optimization_advisor: Instance of AIOptimizationAdvisor
    """
    logger = AIActionLogger()
    
    # Monkey patch the existing classes to add logging
    original_process_command = ai_operator.process_natural_language_command
    original_run_health_check = health_monitor.run_health_check
    original_analyze_recommend = optimization_advisor.analyze_and_recommend
    
    def logged_process_command(command: str, namespace: str = None):
        result = original_process_command(command, namespace)
        
        # Log the command and result
        logger.log_action_taken(
            action="natural_language_command_processed",
            details={
                'command': command,
                'namespace': namespace or ai_operator.namespace,
                'parsed_command': result.get('parsed_command', {})
            },
            result={'success': result['success'], 'output': result.get('output', '')}
        )
        
        return result
    
    def logged_run_health_check():
        report = original_run_health_check()
        
        # Convert report to dict for logging
        report_dict = {
            'timestamp': report.timestamp.isoformat(),
            'cluster_status': report.cluster_status.value,
            'metrics_count': len(report.metrics),
            'issues_count': len(report.issues),
            'recommendations_count': len(report.recommendations)
        }
        
        logger.log_health_check(report_dict)
        return report
    
    def logged_analyze_recommend():
        recommendations = original_analyze_recommend()
        
        for rec in recommendations:
            logger.log_recommendation({
                'id': rec.id,
                'title': rec.title,
                'description': rec.description,
                'priority': rec.priority,
                'category': rec.category,
                'estimated_impact': rec.estimated_impact
            })
        
        return recommendations
    
    # Replace the methods
    ai_operator.process_natural_language_command = logged_process_command
    health_monitor.run_health_check = logged_run_health_check
    optimization_advisor.analyze_and_recommend = logged_analyze_recommend
    
    return logger


# Example usage
if __name__ == "__main__":
    from operator import AIDevOpsOperator
    from health_monitor import AIHealthMonitor
    from optimization_advisor import AIOptimizationAdvisor
    
    # Initialize components
    ai_operator = AIDevOpsOperator()
    health_monitor = AIHealthMonitor()
    optimization_advisor = AIOptimizationAdvisor()
    
    # Integrate logging
    logger = integrate_logging(ai_operator, health_monitor, optimization_advisor)
    
    # Test logging functionality
    print("Testing AI action logging...")
    
    # Generate some recommendations
    recommendations = optimization_advisor.analyze_and_recommend()
    print(f"Generated {len(recommendations)} recommendations")
    
    # Run a health check
    health_report = health_monitor.run_health_check()
    print(f"Completed health check with status: {health_report.cluster_status.value}")
    
    # Test a scaling command
    result = ai_operator.process_natural_language_command("scale frontend-deployment to 3 replicas")
    print(f"Processed command with success: {result['success']}")
    
    # Generate audit report
    audit_report = logger.generate_audit_report()
    print(f"Audit report generated with {audit_report['statistics']['total_entries']} entries")