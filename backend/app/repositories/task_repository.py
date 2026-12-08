import uuid
from datetime import datetime

from sqlalchemy import case, or_, select
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus
from app.schemas.task import SortOrder, TaskSortBy


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        search: str | None = None,
        sort_by: TaskSortBy = TaskSortBy.CREATED_AT,
        sort_order: SortOrder = SortOrder.DESC,
    ) -> list[Task]:
        stmt = select(Task).where(Task.user_id == user_id)

        if status is not None:
            stmt = stmt.where(Task.status == status)

        if priority is not None:
            stmt = stmt.where(Task.priority == priority)

        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Task.title.ilike(pattern),
                    Task.description.ilike(pattern),
                )
            )

        priority_rank = case(
            (Task.priority == TaskPriority.LOW, 1),
            (Task.priority == TaskPriority.MEDIUM, 2),
            (Task.priority == TaskPriority.HIGH, 3),
            else_=0,
        )
        status_rank = case(
            (Task.status == TaskStatus.TODO, 1),
            (Task.status == TaskStatus.IN_PROGRESS, 2),
            (Task.status == TaskStatus.DONE, 3),
            else_=0,
        )

        sort_column_map = {
            TaskSortBy.CREATED_AT: Task.created_at,
            TaskSortBy.COMPLETED_AT: Task.completed_at,
            TaskSortBy.PRIORITY: priority_rank,
            TaskSortBy.STATUS: status_rank,
            TaskSortBy.TITLE: Task.title,
        }
        sort_expr = sort_column_map[sort_by]

        if sort_order == SortOrder.ASC:
            stmt = stmt.order_by(sort_expr.asc().nulls_last(), Task.created_at.desc())
        else:
            stmt = stmt.order_by(sort_expr.desc().nulls_last(), Task.created_at.desc())

        return list(self.db.scalars(stmt).all())

    def get_by_id_for_user(self, task_id: uuid.UUID, user_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        return self.db.scalar(stmt)

    def create(
        self,
        *,
        user_id: uuid.UUID,
        title: str,
        description: str | None,
        status: TaskStatus,
        priority: TaskPriority,
        completed_at: datetime | None,
    ) -> Task:
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            status=status,
            priority=priority,
            completed_at=completed_at,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def save(self, task: Task) -> Task:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()