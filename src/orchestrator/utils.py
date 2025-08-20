"""Utility functions for the Mesh CrewAI Orchestrator."""

import json
import logging
import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional, Union
from datetime import datetime


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Setup logging configuration."""
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),  # Console output
            logging.FileHandler(log_dir / "mesh_crewai.log")  # File output
        ]
    )
    
    return logging.getLogger(__name__)


def load_config(config_path: Union[str, Path]) -> Dict[str, Any]:
    """Load configuration from YAML or JSON file."""
    
    config_path = Path(config_path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    try:
        with open(config_path, 'r') as f:
            if config_path.suffix.lower() in ['.yaml', '.yml']:
                return yaml.safe_load(f)
            elif config_path.suffix.lower() == '.json':
                return json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {config_path.suffix}")
    
    except Exception as e:
        raise ValueError(f"Failed to load configuration from {config_path}: {e}")


def save_results(results: Dict[str, Any], output_path: Union[str, Path]) -> None:
    """Save workflow results to file."""
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Add timestamp to results
    results["saved_at"] = datetime.now().isoformat()
    
    try:
        with open(output_path, 'w') as f:
            if output_path.suffix.lower() == '.json':
                json.dump(results, f, indent=2, default=str)
            elif output_path.suffix.lower() in ['.yaml', '.yml']:
                yaml.dump(results, f, default_flow_style=False)
            else:
                # Default to JSON
                json.dump(results, f, indent=2, default=str)
    
    except Exception as e:
        raise ValueError(f"Failed to save results to {output_path}: {e}")


def validate_environment() -> Dict[str, bool]:
    """Validate required environment variables and dependencies."""
    
    validation_results = {
        "mesh_api_key": bool(os.getenv("MESH_API_KEY")),
        "crewai_available": False,
        "mesh_sdk_available": False,
        "output_dir_writable": False
    }
    
    # Check CrewAI availability
    try:
        import crewai
        validation_results["crewai_available"] = True
    except ImportError:
        pass
    
    # Check Mesh SDK availability
    try:
        import mesh_sdk
        validation_results["mesh_sdk_available"] = True
    except ImportError:
        pass
    
    # Check output directory writability
    try:
        output_dir = Path(os.getenv("OUTPUT_DIR", "outputs"))
        output_dir.mkdir(exist_ok=True)
        test_file = output_dir / "test_write.tmp"
        test_file.write_text("test")
        test_file.unlink()
        validation_results["output_dir_writable"] = True
    except Exception:
        pass
    
    return validation_results


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format."""
    
    if seconds < 60:
        return f"{seconds:.2f}s"
    elif seconds < 3600:
        minutes = seconds // 60
        seconds = seconds % 60
        return f"{int(minutes)}m {seconds:.1f}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60
        return f"{int(hours)}h {int(minutes)}m {seconds:.0f}s"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length."""
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file system usage."""
    
    import re
    
    # Remove or replace invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove multiple underscores
    filename = re.sub(r'_+', '_', filename)
    
    # Remove leading/trailing underscores and dots
    filename = filename.strip('_.')
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename or "unnamed"


def extract_key_metrics(workflow_result: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key metrics from workflow result."""
    
    metrics = {
        "success": workflow_result.get("success", False),
        "execution_time": workflow_result.get("execution_time", 0),
        "agents_used": len(workflow_result.get("agents_used", [])),
        "tasks_completed": workflow_result.get("tasks_completed", 0),
        "timestamp": workflow_result.get("timestamp", datetime.now().timestamp())
    }
    
    # Add result quality metrics if available
    if workflow_result.get("success") and workflow_result.get("result"):
        result_text = str(workflow_result["result"])
        metrics.update({
            "result_length": len(result_text),
            "result_word_count": len(result_text.split()),
        })
    
    return metrics


def create_workflow_summary(workflow_result: Dict[str, Any]) -> str:
    """Create a human-readable summary of workflow execution."""
    
    workflow_id = workflow_result.get("workflow_id", "Unknown")
    success = workflow_result.get("success", False)
    execution_time = workflow_result.get("execution_time", 0)
    agents_used = workflow_result.get("agents_used", [])
    
    status = "✅ SUCCESS" if success else "❌ FAILED"
    duration = format_duration(execution_time)
    
    summary = f"""
🎯 Workflow Summary: {workflow_id}
{'='*50}
Status: {status}
Duration: {duration}
Agents: {len(agents_used)} ({', '.join(agents_used) if agents_used else 'None'})
"""
    
    if success:
        result_length = len(str(workflow_result.get("result", "")))
        summary += f"Result: {result_length} characters generated\n"
    else:
        error = workflow_result.get("error", "Unknown error")
        summary += f"Error: {truncate_text(error, 100)}\n"
    
    return summary


class WorkflowTimer:
    """Context manager for timing workflow operations."""
    
    def __init__(self, operation_name: str = "Operation"):
        self.operation_name = operation_name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = datetime.now()
        duration = (self.end_time - self.start_time).total_seconds()
        
        if exc_type is None:
            print(f"✅ {self.operation_name} completed in {format_duration(duration)}")
        else:
            print(f"❌ {self.operation_name} failed after {format_duration(duration)}")
    
    @property
    def duration(self) -> Optional[float]:
        """Get duration in seconds if timing is complete."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None


def merge_configs(base_config: Dict[str, Any], override_config: Dict[str, Any]) -> Dict[str, Any]:
    """Merge configuration dictionaries with override precedence."""
    
    merged = base_config.copy()
    
    for key, value in override_config.items():
        if isinstance(value, dict) and key in merged and isinstance(merged[key], dict):
            merged[key] = merge_configs(merged[key], value)
        else:
            merged[key] = value
    
    return merged


def ensure_directory(directory: Union[str, Path]) -> Path:
    """Ensure directory exists and return Path object."""
    
    dir_path = Path(directory)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path