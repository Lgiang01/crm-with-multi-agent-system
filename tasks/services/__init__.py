"""
Tasks Domain Services Package (WP3).
"""
from tasks.services.tasks import (
    create_task,
    update_task_status,
    complete_task_part,
)

__all__ = [
    'create_task',
    'update_task_status',
    'complete_task_part',
]
