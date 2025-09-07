"""
Analytics and Monitoring utilities for WhatsApp Voice Call Bot
Provides comprehensive call analytics, performance monitoring, and reporting
"""
import time
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

@dataclass
class CallAnalytics:
    """Call analytics data structure"""
    call_id: str
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    from_number: str = ""
    to_number: str = ""
    status: str = "unknown"
    ai_response_count: int = 0
    conversation_turns: int = 0
    total_processing_time_ms: float = 0.0
    average_response_time_ms: float = 0.0
    stt_confidence_scores: List[float] = None
    cost_estimate: float = 0.0
    error_count: int = 0
    error_types: List[str] = None
    
    def __post_init__(self):
        if self.stt_confidence_scores is None:
            self.stt_confidence_scores = []
        if self.error_types is None:
            self.error_types = []

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: float
    active_calls: int
    total_calls_today: int
    total_ai_responses_today: int
    average_response_time_ms: float
    error_rate: float
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    disk_usage: float = 0.0

class AnalyticsCollector:
    """
    Comprehensive analytics and monitoring for the voice bot
    """
    
    def __init__(self, max_history_size: int = 1000):
        self.max_history_size = max_history_size
        
        # Call analytics storage
        self.call_analytics: Dict[str, CallAnalytics] = {}
        self.completed_calls_history: deque = deque(maxlen=max_history_size)
        
        # System metrics
        self.system_metrics_history: deque = deque(maxlen=100)  # Last 100 metrics
        
        # Performance tracking
        self.response_times: deque = deque(maxlen=1000)  # Last 1000 response times
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.daily_stats: Dict[str, Dict[str, Any]] = defaultdict(dict)
        
        # Real-time statistics
        self.start_time = time.time()
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        
        logger.info("📊 Analytics Collector initialized")
    
    def start_call_tracking(self, call_id: str, from_number: str, to_number: str) -> None:
        """
        Start tracking a new call
        """
        analytics = CallAnalytics(
            call_id=call_id,
            start_time=time.time(),
            from_number=from_number,
            to_number=to_number,
            status="in_progress"
        )
        
        self.call_analytics[call_id] = analytics
        self.total_calls += 1
        
        logger.info(f"📊 Started tracking call: {call_id}")
    
    def update_call_analytics(self, call_id: str, **updates) -> None:
        """
        Update call analytics with new data
        """
        if call_id not in self.call_analytics:
            logger.warning(f"📊 Call {call_id} not found in analytics")
            return
        
        analytics = self.call_analytics[call_id]
        
        for key, value in updates.items():
            if hasattr(analytics, key):
                setattr(analytics, key, value)
        
        # Calculate derived metrics
        if analytics.end_time and analytics.start_time:
            analytics.duration = analytics.end_time - analytics.start_time
        
        if analytics.ai_response_count > 0 and analytics.total_processing_time_ms > 0:
            analytics.average_response_time_ms = analytics.total_processing_time_ms / analytics.ai_response_count
    
    def end_call_tracking(self, call_id: str, status: str = "completed") -> None:
        """
        End call tracking and move to history
        """
        if call_id not in self.call_analytics:
            logger.warning(f"📊 Call {call_id} not found in analytics")
            return
        
        analytics = self.call_analytics[call_id]
        analytics.end_time = time.time()
        analytics.status = status
        
        if analytics.start_time:
            analytics.duration = analytics.end_time - analytics.start_time
        
        # Update counters
        if status == "completed":
            self.successful_calls += 1
        else:
            self.failed_calls += 1
        
        # Move to history
        self.completed_calls_history.append(analytics)
        
        # Update daily stats
        self._update_daily_stats(analytics)
        
        # Remove from active tracking
        del self.call_analytics[call_id]
        
        logger.info(f"📊 Ended tracking call: {call_id} (status: {status})")
    
    def record_ai_response(self, call_id: str, response_time_ms: float, confidence: float = None) -> None:
        """
        Record an AI response and its metrics
        """
        if call_id in self.call_analytics:
            analytics = self.call_analytics[call_id]
            analytics.ai_response_count += 1
            analytics.conversation_turns += 1
            analytics.total_processing_time_ms += response_time_ms
            
            if confidence is not None:
                analytics.stt_confidence_scores.append(confidence)
        
        # Track response time globally
        self.response_times.append(response_time_ms)
    
    def record_error(self, call_id: str = None, error_type: str = "unknown", error_message: str = "") -> None:
        """
        Record an error occurrence
        """
        self.error_counts[error_type] += 1
        
        if call_id and call_id in self.call_analytics:
            analytics = self.call_analytics[call_id]
            analytics.error_count += 1
            analytics.error_types.append(error_type)
        
        logger.warning(f"📊 Recorded error: {error_type} - {error_message}")
    
    def record_system_metrics(self, active_calls: int, **additional_metrics) -> None:
        """
        Record system performance metrics
        """
        now = time.time()
        today_key = datetime.fromtimestamp(now).strftime('%Y-%m-%d')
        
        # Calculate metrics
        total_calls_today = self.daily_stats.get(today_key, {}).get('total_calls', 0)
        total_responses_today = self.daily_stats.get(today_key, {}).get('total_ai_responses', 0)
        
        avg_response_time = (
            sum(self.response_times) / len(self.response_times)
            if self.response_times else 0.0
        )
        
        total_errors = sum(self.error_counts.values())
        error_rate = (
            (total_errors / self.total_calls * 100)
            if self.total_calls > 0 else 0.0
        )
        
        metrics = SystemMetrics(
            timestamp=now,
            active_calls=active_calls,
            total_calls_today=total_calls_today,
            total_ai_responses_today=total_responses_today,
            average_response_time_ms=avg_response_time,
            error_rate=error_rate,
            **additional_metrics
        )
        
        self.system_metrics_history.append(metrics)
    
    def get_call_analytics(self, call_id: str) -> Optional[Dict[str, Any]]:
        """
        Get analytics for a specific call
        """
        # Check active calls
        if call_id in self.call_analytics:
            return asdict(self.call_analytics[call_id])
        
        # Check completed calls
        for analytics in self.completed_calls_history:
            if analytics.call_id == call_id:
                return asdict(analytics)
        
        return None
    
    def get_system_overview(self) -> Dict[str, Any]:
        """
        Get comprehensive system overview
        """
        uptime = time.time() - self.start_time
        
        # Calculate success rate
        success_rate = (
            (self.successful_calls / self.total_calls * 100)
            if self.total_calls > 0 else 0.0
        )
        
        # Get recent performance metrics
        recent_response_times = list(self.response_times)[-100:] if self.response_times else []
        avg_response_time = (
            sum(recent_response_times) / len(recent_response_times)
            if recent_response_times else 0.0
        )
        
        return {
            "system_status": {
                "uptime_seconds": uptime,
                "uptime_human": self._format_duration(uptime),
                "active_calls": len(self.call_analytics),
                "total_calls": self.total_calls,
                "successful_calls": self.successful_calls,
                "failed_calls": self.failed_calls,
                "success_rate_percent": success_rate
            },
            "performance_metrics": {
                "average_response_time_ms": avg_response_time,
                "response_time_p95_ms": self._calculate_percentile(recent_response_times, 95),
                "response_time_p99_ms": self._calculate_percentile(recent_response_times, 99),
                "total_ai_responses": sum(
                    analytics.ai_response_count 
                    for analytics in self.call_analytics.values()
                ) + sum(
                    analytics.ai_response_count 
                    for analytics in self.completed_calls_history
                )
            },
            "error_analysis": {
                "total_errors": sum(self.error_counts.values()),
                "error_breakdown": dict(self.error_counts),
                "error_rate_percent": (
                    sum(self.error_counts.values()) / self.total_calls * 100
                    if self.total_calls > 0 else 0.0
                )
            },
            "recent_calls": [
                asdict(analytics) 
                for analytics in list(self.completed_calls_history)[-10:]
            ]
        }
    
    def get_daily_report(self, date: str = None) -> Dict[str, Any]:
        """
        Get daily analytics report
        """
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        daily_data = self.daily_stats.get(date, {})
        
        return {
            "date": date,
            "summary": daily_data,
            "call_volume_by_hour": daily_data.get('hourly_breakdown', {}),
            "top_error_types": daily_data.get('top_errors', {}),
            "performance_summary": daily_data.get('performance', {})
        }
    
    def _update_daily_stats(self, analytics: CallAnalytics) -> None:
        """
        Update daily statistics with completed call
        """
        date_key = datetime.fromtimestamp(analytics.start_time).strftime('%Y-%m-%d')
        hour_key = datetime.fromtimestamp(analytics.start_time).strftime('%H')
        
        if date_key not in self.daily_stats:
            self.daily_stats[date_key] = {
                'total_calls': 0,
                'successful_calls': 0,
                'failed_calls': 0,
                'total_ai_responses': 0,
                'total_duration': 0.0,
                'hourly_breakdown': defaultdict(int),
                'top_errors': defaultdict(int),
                'performance': {
                    'response_times': [],
                    'confidence_scores': []
                }
            }
        
        daily = self.daily_stats[date_key]
        daily['total_calls'] += 1
        
        if analytics.status == 'completed':
            daily['successful_calls'] += 1
        else:
            daily['failed_calls'] += 1
        
        daily['total_ai_responses'] += analytics.ai_response_count
        if analytics.duration:
            daily['total_duration'] += analytics.duration
        
        daily['hourly_breakdown'][hour_key] += 1
        
        # Record errors
        for error_type in analytics.error_types:
            daily['top_errors'][error_type] += 1
        
        # Record performance metrics
        if analytics.average_response_time_ms > 0:
            daily['performance']['response_times'].append(analytics.average_response_time_ms)
        
        daily['performance']['confidence_scores'].extend(analytics.stt_confidence_scores)
    
    def _calculate_percentile(self, data: List[float], percentile: int) -> float:
        """
        Calculate percentile from data
        """
        if not data:
            return 0.0
        
        sorted_data = sorted(data)
        index = int((percentile / 100) * len(sorted_data))
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def _format_duration(self, seconds: float) -> str:
        """
        Format duration in human-readable format
        """
        if seconds < 60:
            return f"{seconds:.1f} seconds"
        elif seconds < 3600:
            return f"{seconds/60:.1f} minutes"
        else:
            return f"{seconds/3600:.1f} hours"
    
    def export_analytics(self, format: str = "json") -> str:
        """
        Export analytics data
        """
        data = {
            "system_overview": self.get_system_overview(),
            "active_calls": [
                asdict(analytics) 
                for analytics in self.call_analytics.values()
            ],
            "recent_completed_calls": [
                asdict(analytics) 
                for analytics in list(self.completed_calls_history)[-50:]
            ],
            "daily_stats": dict(self.daily_stats),
            "export_timestamp": time.time()
        }
        
        if format.lower() == "json":
            return json.dumps(data, indent=2, default=str)
        else:
            return str(data)

# Global analytics collector instance
analytics_collector = AnalyticsCollector()