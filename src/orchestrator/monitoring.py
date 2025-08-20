"""Monitoring and metrics collection for Mesh CrewAI Orchestrator."""

import time
import threading
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@dataclass
class WorkflowMetrics:
    """Metrics for a single workflow execution."""
    
    workflow_id: str
    start_time: float
    end_time: Optional[float] = None
    success: Optional[bool] = None
    agents_used: List[str] = field(default_factory=list)
    tasks_completed: int = 0
    tools_used: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    
    @property
    def duration(self) -> Optional[float]:
        """Get workflow duration in seconds."""
        if self.end_time:
            return self.end_time - self.start_time
        return None
    
    @property
    def is_complete(self) -> bool:
        """Check if workflow is complete."""
        return self.end_time is not None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "workflow_id": self.workflow_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "success": self.success,
            "agents_used": self.agents_used,
            "tasks_completed": self.tasks_completed,
            "tools_used": self.tools_used,
            "error_message": self.error_message
        }


class MetricsCollector:
    """Collects and analyzes workflow execution metrics."""
    
    def __init__(self, max_history: int = 1000):
        """Initialize metrics collector."""
        
        self.max_history = max_history
        self.workflows: Dict[str, WorkflowMetrics] = {}
        self.history: List[WorkflowMetrics] = []
        
        # Aggregated metrics
        self.total_workflows = 0
        self.successful_workflows = 0
        self.failed_workflows = 0
        self.total_execution_time = 0.0
        
        # Agent and tool usage tracking
        self.agent_usage = Counter()
        self.tool_usage = Counter() 
        self.error_patterns = Counter()
        
        # Performance tracking
        self.response_times = []
        self.concurrent_workflows = 0
        self.peak_concurrent = 0
        
        # Thread safety
        self._lock = threading.Lock()
        
        logger.info("📊 Metrics collector initialized")
    
    def start_workflow(self, workflow_id: str, agents_used: List[str] = None) -> None:
        """Start tracking a new workflow."""
        
        with self._lock:
            workflow_metrics = WorkflowMetrics(
                workflow_id=workflow_id,
                start_time=time.time(),
                agents_used=agents_used or []
            )
            
            self.workflows[workflow_id] = workflow_metrics
            self.total_workflows += 1
            self.concurrent_workflows += 1
            
            # Track peak concurrency
            if self.concurrent_workflows > self.peak_concurrent:
                self.peak_concurrent = self.concurrent_workflows
            
            # Update agent usage
            for agent in agents_used or []:
                self.agent_usage[agent] += 1
        
        logger.debug(f"📊 Started tracking workflow: {workflow_id}")
    
    def update_workflow(
        self, 
        workflow_id: str, 
        tasks_completed: int = None,
        tools_used: List[str] = None
    ) -> None:
        """Update workflow metrics during execution."""
        
        with self._lock:
            if workflow_id in self.workflows:
                workflow = self.workflows[workflow_id]
                
                if tasks_completed is not None:
                    workflow.tasks_completed = tasks_completed
                
                if tools_used:
                    workflow.tools_used.extend(tools_used)
                    for tool in tools_used:
                        self.tool_usage[tool] += 1
    
    def complete_workflow(
        self, 
        workflow_id: str, 
        success: bool, 
        duration: float = None,
        error_message: str = None
    ) -> None:
        """Mark workflow as completed and record final metrics."""
        
        with self._lock:
            if workflow_id in self.workflows:
                workflow = self.workflows[workflow_id]
                workflow.end_time = time.time()
                workflow.success = success
                
                if error_message:
                    workflow.error_message = error_message
                    self.error_patterns[error_message[:100]] += 1  # Truncate for patterns
                
                # Update aggregated metrics
                if success:
                    self.successful_workflows += 1
                else:
                    self.failed_workflows += 1
                
                execution_time = workflow.duration or duration or 0
                self.total_execution_time += execution_time
                self.response_times.append(execution_time)
                
                # Move to history and cleanup
                self.history.append(workflow)
                del self.workflows[workflow_id]
                
                self.concurrent_workflows -= 1
                
                # Maintain history size limit
                if len(self.history) > self.max_history:
                    self.history = self.history[-self.max_history:]
                
                # Maintain response times limit
                if len(self.response_times) > self.max_history:
                    self.response_times = self.response_times[-self.max_history:]
        
        logger.debug(f"📊 Completed workflow tracking: {workflow_id} ({'✅' if success else '❌'})")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get comprehensive metrics summary."""
        
        with self._lock:
            # Calculate averages and percentiles
            avg_response_time = 0.0
            p95_response_time = 0.0
            p99_response_time = 0.0
            
            if self.response_times:
                avg_response_time = sum(self.response_times) / len(self.response_times)
                sorted_times = sorted(self.response_times)
                p95_index = int(0.95 * len(sorted_times))
                p99_index = int(0.99 * len(sorted_times))
                p95_response_time = sorted_times[min(p95_index, len(sorted_times) - 1)]
                p99_response_time = sorted_times[min(p99_index, len(sorted_times) - 1)]
            
            success_rate = 0.0
            if self.total_workflows > 0:
                success_rate = self.successful_workflows / self.total_workflows
            
            return {
                "overview": {
                    "total_workflows": self.total_workflows,
                    "successful_workflows": self.successful_workflows,
                    "failed_workflows": self.failed_workflows,
                    "success_rate": success_rate,
                    "active_workflows": self.concurrent_workflows,
                    "peak_concurrent": self.peak_concurrent
                },
                "performance": {
                    "total_execution_time": self.total_execution_time,
                    "average_response_time": avg_response_time,
                    "p95_response_time": p95_response_time,
                    "p99_response_time": p99_response_time,
                    "throughput": self._calculate_throughput()
                },
                "usage": {
                    "most_used_agents": self.agent_usage.most_common(5),
                    "most_used_tools": self.tool_usage.most_common(5),
                    "total_unique_agents": len(self.agent_usage),
                    "total_unique_tools": len(self.tool_usage)
                },
                "errors": {
                    "common_error_patterns": self.error_patterns.most_common(5),
                    "total_error_types": len(self.error_patterns)
                },
                "timestamp": time.time()
            }
    
    def _calculate_throughput(self) -> float:
        """Calculate workflows per minute based on recent history."""
        
        if not self.history:
            return 0.0
        
        # Calculate throughput over last hour
        one_hour_ago = time.time() - 3600
        recent_workflows = [
            w for w in self.history 
            if w.end_time and w.end_time > one_hour_ago
        ]
        
        if len(recent_workflows) < 2:
            return 0.0
        
        time_span = max(w.end_time for w in recent_workflows) - min(w.start_time for w in recent_workflows)
        return (len(recent_workflows) / max(time_span, 1)) * 60  # workflows per minute
    
    def get_agent_performance(self, agent_name: str) -> Dict[str, Any]:
        """Get performance metrics for a specific agent."""
        
        with self._lock:
            agent_workflows = [
                w for w in self.history 
                if agent_name in w.agents_used
            ]
            
            if not agent_workflows:
                return {"message": f"No data found for agent: {agent_name}"}
            
            successful = [w for w in agent_workflows if w.success]
            failed = [w for w in agent_workflows if not w.success]
            
            durations = [w.duration for w in agent_workflows if w.duration]
            avg_duration = sum(durations) / len(durations) if durations else 0
            
            return {
                "agent_name": agent_name,
                "total_workflows": len(agent_workflows),
                "successful": len(successful),
                "failed": len(failed),
                "success_rate": len(successful) / len(agent_workflows),
                "average_duration": avg_duration,
                "usage_count": self.agent_usage[agent_name]
            }
    
    def get_recent_workflows(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent workflow metrics."""
        
        with self._lock:
            recent = self.history[-limit:] if self.history else []
            return [w.to_dict() for w in reversed(recent)]
    
    def export_metrics(self, filepath: str) -> None:
        """Export metrics to file."""
        
        import json
        from pathlib import Path
        
        with self._lock:
            data = {
                "summary": self.get_summary(),
                "recent_workflows": self.get_recent_workflows(50),
                "agent_performance": {
                    name: self.get_agent_performance(name)
                    for name in self.agent_usage.keys()
                },
                "export_timestamp": datetime.now().isoformat()
            }
        
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        logger.info(f"📊 Metrics exported to: {filepath}")
    
    def reset(self) -> None:
        """Reset all metrics (use with caution)."""
        
        with self._lock:
            self.workflows.clear()
            self.history.clear()
            
            self.total_workflows = 0
            self.successful_workflows = 0
            self.failed_workflows = 0
            self.total_execution_time = 0.0
            
            self.agent_usage.clear()
            self.tool_usage.clear()
            self.error_patterns.clear()
            
            self.response_times.clear()
            self.concurrent_workflows = 0
            self.peak_concurrent = 0
        
        logger.info("📊 All metrics have been reset")


class PerformanceMonitor:
    """Real-time performance monitoring and alerting."""
    
    def __init__(self, metrics_collector: MetricsCollector):
        """Initialize performance monitor."""
        
        self.metrics = metrics_collector
        self.alerts_enabled = True
        self.thresholds = {
            "max_response_time": 300.0,  # 5 minutes
            "min_success_rate": 0.8,     # 80%
            "max_concurrent": 10,        # workflows
            "max_error_rate": 0.2        # 20%
        }
        
        self.alert_history = []
        self._last_alert_time = {}
        self._alert_cooldown = 300  # 5 minutes
        
        logger.info("🚨 Performance monitor initialized")
    
    def check_performance(self) -> List[Dict[str, Any]]:
        """Check performance against thresholds and generate alerts."""
        
        if not self.alerts_enabled:
            return []
        
        alerts = []
        summary = self.metrics.get_summary()
        current_time = time.time()
        
        # Check response time
        avg_response = summary["performance"]["average_response_time"]
        if avg_response > self.thresholds["max_response_time"]:
            alert = {
                "type": "performance",
                "severity": "warning",
                "message": f"Average response time ({avg_response:.2f}s) exceeds threshold ({self.thresholds['max_response_time']}s)",
                "timestamp": current_time,
                "metric": "response_time",
                "value": avg_response,
                "threshold": self.thresholds["max_response_time"]
            }
            
            if self._should_send_alert("response_time", current_time):
                alerts.append(alert)
        
        # Check success rate
        success_rate = summary["overview"]["success_rate"]
        if success_rate < self.thresholds["min_success_rate"]:
            alert = {
                "type": "reliability",
                "severity": "error",
                "message": f"Success rate ({success_rate:.1%}) below threshold ({self.thresholds['min_success_rate']:.1%})",
                "timestamp": current_time,
                "metric": "success_rate",
                "value": success_rate,
                "threshold": self.thresholds["min_success_rate"]
            }
            
            if self._should_send_alert("success_rate", current_time):
                alerts.append(alert)
        
        # Check concurrent workflows
        active_workflows = summary["overview"]["active_workflows"]
        if active_workflows > self.thresholds["max_concurrent"]:
            alert = {
                "type": "capacity",
                "severity": "warning", 
                "message": f"Active workflows ({active_workflows}) exceeds threshold ({self.thresholds['max_concurrent']})",
                "timestamp": current_time,
                "metric": "concurrent_workflows",
                "value": active_workflows,
                "threshold": self.thresholds["max_concurrent"]
            }
            
            if self._should_send_alert("concurrent_workflows", current_time):
                alerts.append(alert)
        
        # Store alerts in history
        self.alert_history.extend(alerts)
        
        # Limit alert history size
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]
        
        return alerts
    
    def _should_send_alert(self, alert_type: str, current_time: float) -> bool:
        """Check if alert should be sent based on cooldown period."""
        
        last_alert = self._last_alert_time.get(alert_type, 0)
        
        if current_time - last_alert > self._alert_cooldown:
            self._last_alert_time[alert_type] = current_time
            return True
        
        return False
    
    def get_alerts(self, severity: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent alerts, optionally filtered by severity."""
        
        alerts = self.alert_history
        
        if severity:
            alerts = [a for a in alerts if a["severity"] == severity]
        
        return list(reversed(alerts[-limit:]))
    
    def update_thresholds(self, new_thresholds: Dict[str, float]) -> None:
        """Update performance thresholds."""
        
        self.thresholds.update(new_thresholds)
        logger.info(f"🚨 Performance thresholds updated: {new_thresholds}")
    
    def enable_alerts(self) -> None:
        """Enable performance alerts."""
        self.alerts_enabled = True
        logger.info("🚨 Performance alerts enabled")
    
    def disable_alerts(self) -> None:
        """Disable performance alerts."""
        self.alerts_enabled = False
        logger.info("🚨 Performance alerts disabled")