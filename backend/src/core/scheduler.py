"""
Scheduler for managing periodic monitoring tasks.
Uses priority queue for efficient task scheduling with background worker thread.
"""
import heapq
import threading
import time
from datetime import datetime, timedelta
from typing import Optional, Callable, Dict, List
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    """Status of a scheduled task."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass(order=True)
class ScheduledTask:
    """Represents a scheduled monitoring task."""
    next_run: datetime = field(compare=True)
    task_id: str = field(compare=False)
    url: str = field(compare=False)
    interval: timedelta = field(compare=False)
    callback: Callable = field(compare=False, repr=False)
    retry_count: int = field(default=0, compare=False)
    max_retries: int = field(default=3, compare=False)
    backoff_factor: int = field(default=2, compare=False)
    status: TaskStatus = field(default=TaskStatus.PENDING, compare=False)
    last_run: Optional[datetime] = field(default=None, compare=False)
    last_error: Optional[str] = field(default=None, compare=False)


class Scheduler:
    """
    Manages periodic monitoring tasks with priority queue scheduling.
    
    Features:
    - Priority queue ordered by next execution time
    - Background worker thread for task execution
    - Exponential backoff retry logic
    - Task status tracking
    - Concurrent task execution support
    """
    
    def __init__(
        self,
        max_workers: int = 5,
        check_interval: float = 1.0
    ):
        """
        Initialize Scheduler.
        
        Args:
            max_workers: Maximum number of concurrent tasks
            check_interval: How often to check for tasks (seconds)
        """
        self.max_workers = max_workers
        self.check_interval = check_interval
        
        # Task storage
        self.tasks: Dict[str, ScheduledTask] = {}
        self.task_queue: List[ScheduledTask] = []
        self.queue_lock = threading.Lock()
        
        # Worker thread
        self.running = False
        self.worker_thread: Optional[threading.Thread] = None
        self.active_tasks: Dict[str, threading.Thread] = {}
        
        logger.info(f"Scheduler initialized with {max_workers} max workers")
    
    def add_monitoring_task(
        self,
        url: str,
        interval: timedelta,
        callback: Callable,
        task_id: Optional[str] = None
    ) -> str:
        """
        Add a new monitoring task.
        
        Args:
            url: Website URL to monitor
            interval: Monitoring interval
            callback: Function to call for monitoring
            task_id: Optional custom task ID
        
        Returns:
            Task ID
        """
        # Generate task ID if not provided
        if task_id is None:
            task_id = f"task_{url}_{int(time.time())}"
        
        # Check if task already exists
        if task_id in self.tasks:
            logger.warning(f"Task {task_id} already exists, updating...")
            self.remove_monitoring_task(task_id)
        
        # Create task
        task = ScheduledTask(
            next_run=datetime.utcnow(),  # Run immediately
            task_id=task_id,
            url=url,
            interval=interval,
            callback=callback
        )
        
        # Add to storage and queue
        with self.queue_lock:
            self.tasks[task_id] = task
            heapq.heappush(self.task_queue, task)
        
        logger.info(f"Added monitoring task {task_id} for {url} (interval: {interval})")
        return task_id
    
    def remove_monitoring_task(self, task_id: str) -> bool:
        """
        Remove a monitoring task.
        
        Args:
            task_id: Task ID to remove
        
        Returns:
            True if removed, False if not found
        """
        with self.queue_lock:
            if task_id not in self.tasks:
                logger.warning(f"Task {task_id} not found")
                return False
            
            # Remove from storage
            task = self.tasks.pop(task_id)
            
            # Rebuild queue without this task
            self.task_queue = [t for t in self.task_queue if t.task_id != task_id]
            heapq.heapify(self.task_queue)
        
        logger.info(f"Removed monitoring task {task_id}")
        return True
    
    def update_interval(self, task_id: str, new_interval: timedelta) -> bool:
        """
        Update monitoring interval for a task.
        
        Args:
            task_id: Task ID
            new_interval: New monitoring interval
        
        Returns:
            True if updated, False if not found
        """
        with self.queue_lock:
            if task_id not in self.tasks:
                logger.warning(f"Task {task_id} not found")
                return False
            
            task = self.tasks[task_id]
            task.interval = new_interval
            
            # Recalculate next run time
            if task.last_run:
                task.next_run = task.last_run + new_interval
            
            # Rebuild queue to maintain heap property
            heapq.heapify(self.task_queue)
        
        logger.info(f"Updated interval for task {task_id} to {new_interval}")
        return True
    
    def trigger_immediate_check(self, url: str) -> bool:
        """
        Trigger an immediate check for a URL.
        
        Args:
            url: Website URL
        
        Returns:
            True if task found and triggered, False otherwise
        """
        with self.queue_lock:
            # Find task for this URL
            task = None
            for t in self.tasks.values():
                if t.url == url:
                    task = t
                    break
            
            if not task:
                logger.warning(f"No task found for URL: {url}")
                return False
            
            # Set next run to now
            task.next_run = datetime.utcnow()
            
            # Rebuild queue
            heapq.heapify(self.task_queue)
        
        logger.info(f"Triggered immediate check for {url}")
        return True
    
    def start(self) -> None:
        """Start the scheduler worker thread."""
        if self.running:
            logger.warning("Scheduler already running")
            return
        
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        logger.info("Scheduler started")
    
    def stop(self) -> None:
        """Stop the scheduler worker thread."""
        if not self.running:
            logger.warning("Scheduler not running")
            return
        
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5.0)
        
        # Wait for active tasks to complete
        for task_id, thread in list(self.active_tasks.items()):
            thread.join(timeout=2.0)
        
        logger.info("Scheduler stopped")
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """
        Get status of a task.
        
        Args:
            task_id: Task ID
        
        Returns:
            Task status dictionary or None if not found
        """
        with self.queue_lock:
            task = self.tasks.get(task_id)
            if not task:
                return None
            
            return {
                "task_id": task.task_id,
                "url": task.url,
                "status": task.status.value,
                "next_run": task.next_run.isoformat(),
                "last_run": task.last_run.isoformat() if task.last_run else None,
                "interval": str(task.interval),
                "retry_count": task.retry_count,
                "last_error": task.last_error
            }
    
    def get_all_tasks(self) -> List[Dict]:
        """Get status of all tasks."""
        with self.queue_lock:
            return [self.get_task_status(task_id) for task_id in self.tasks.keys()]
    
    def _worker_loop(self) -> None:
        """Main worker loop that checks and executes tasks."""
        logger.info("Scheduler worker loop started")
        
        while self.running:
            try:
                # Check for tasks to execute
                self._check_and_execute_tasks()
                
                # Sleep before next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Error in scheduler worker loop: {e}", exc_info=True)
                time.sleep(self.check_interval)
        
        logger.info("Scheduler worker loop stopped")
    
    def _check_and_execute_tasks(self) -> None:
        """Check for due tasks and execute them."""
        now = datetime.utcnow()
        tasks_to_execute = []
        
        with self.queue_lock:
            # Check if we have capacity
            if len(self.active_tasks) >= self.max_workers:
                return
            
            # Get tasks that are due
            while self.task_queue and self.task_queue[0].next_run <= now:
                if len(self.active_tasks) + len(tasks_to_execute) >= self.max_workers:
                    break
                
                task = heapq.heappop(self.task_queue)
                
                # Skip if task is already running
                if task.task_id in self.active_tasks:
                    # Re-add to queue
                    heapq.heappush(self.task_queue, task)
                    continue
                
                tasks_to_execute.append(task)
        
        # Execute tasks
        for task in tasks_to_execute:
            self._execute_task(task)
    
    def _execute_task(self, task: ScheduledTask) -> None:
        """Execute a task in a separate thread."""
        def task_wrapper():
            try:
                task.status = TaskStatus.RUNNING
                task.last_run = datetime.utcnow()
                
                logger.debug(f"Executing task {task.task_id} for {task.url}")
                
                # Execute callback
                task.callback(task.url)
                
                # Task succeeded
                task.status = TaskStatus.COMPLETED
                task.retry_count = 0
                task.last_error = None
                
                logger.debug(f"Task {task.task_id} completed successfully")
                
            except Exception as e:
                # Task failed
                task.status = TaskStatus.FAILED
                task.last_error = str(e)
                task.retry_count += 1
                
                logger.error(f"Task {task.task_id} failed (attempt {task.retry_count}): {e}")
                
                # Apply exponential backoff if retries remain
                if task.retry_count < task.max_retries:
                    backoff_seconds = task.backoff_factor ** task.retry_count
                    task.next_run = datetime.utcnow() + timedelta(seconds=backoff_seconds)
                    logger.info(f"Task {task.task_id} will retry in {backoff_seconds}s")
                else:
                    # Max retries reached, schedule for next regular interval
                    task.next_run = datetime.utcnow() + task.interval
                    task.retry_count = 0
                    logger.warning(f"Task {task.task_id} max retries reached, scheduling for next interval")
            
            finally:
                # Schedule next run
                if task.status == TaskStatus.COMPLETED:
                    task.next_run = datetime.utcnow() + task.interval
                
                task.status = TaskStatus.PENDING
                
                # Re-add to queue
                with self.queue_lock:
                    heapq.heappush(self.task_queue, task)
                    
                    # Remove from active tasks
                    if task.task_id in self.active_tasks:
                        del self.active_tasks[task.task_id]
        
        # Start task thread
        thread = threading.Thread(target=task_wrapper, daemon=True)
        self.active_tasks[task.task_id] = thread
        thread.start()
