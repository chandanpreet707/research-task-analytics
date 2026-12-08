import uuid
from datetime import UTC, datetime

from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.task_repository import TaskRepository
from app.schemas.task import SortOrder, TaskCreate, TaskSortBy, TaskUpdate


class TaskNotFoundError(Exception):
    """Raised when a task does not exist or is not owned by the requesting user."""


class TaskService:
    def __init__(self, task_repo: TaskRepository) -> None:
        self.task_repo = task_repo

    def list_tasks(
        self,
        user_id: uuid.UUID,
        *,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        search: str | None = None,
        sort_by: TaskSortBy = TaskSortBy.CREATED_AT,
        sort_order: SortOrder = SortOrder.DESC,
    ) -> list[Task]:
        return self.task_repo.list_for_user(
            user_id,
            status=status,
            priority=priority,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def get_task_for_user(self, user_id: uuid.UUID, task_id: uuid.UUID) -> Task:
        task = self.task_repo.get_by_id_for_user(task_id=task_id, user_id=user_id)
        if task is None:
            raise TaskNotFoundError("Task not found")
        return task

    def create_task(self, user_id: uuid.UUID, payload: TaskCreate) -> Task:
        completed_at = datetime.now(UTC) if payload.status == TaskStatus.DONE else None
        return self.task_repo.create(
            user_id=user_id,
            title=payload.title,
            description=payload.description,
            status=payload.status,
            priority=payload.priority,
            completed_at=completed_at,
        )

    def update_task(self, user_id: uuid.UUID, task_id: uuid.UUID, payload: TaskUpdate) -> Task:
        task = self.get_task_for_user(user_id=user_id, task_id=task_id)
        fields_set = payload.model_fields_set

        if "title" in fields_set and payload.title is not None:
            task.title = payload.title

        if "description" in fields_set:
            task.description = payload.description

        if "priority" in fields_set and payload.priority is not None:
            task.priority = payload.priority

        if "status" in fields_set and payload.status is not None:
            new_status = payload.status
            if new_status == TaskStatus.DONE and task.status != TaskStatus.DONE:
                task.completed_at = datetime.now(UTC)
            elif new_status != TaskStatus.DONE and task.status == TaskStatus.DONE:
                task.completed_at = None
            task.status = new_status

        return self.task_repo.save(task)

    def delete_task(self, user_id: uuid.UUID, task_id: uuid.UUID) -> None:
        task = self.get_task_for_user(user_id=user_id, task_id=task_id)
        self.task_repo.delete(task)