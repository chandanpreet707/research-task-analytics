import { apiClient } from './client';
import type {
  SortOrder,
  Task,
  TaskCreatePayload,
  TaskPriority,
  TaskSortBy,
  TaskStatus,
  TaskUpdatePayload,
} from '../types/api';

export interface TaskQueryParams {
  status?: TaskStatus | '';
  priority?: TaskPriority | '';
  search?: string;
  sort_by?: TaskSortBy;
  sort_order?: SortOrder;
}

export async function fetchTasks(params: TaskQueryParams = {}): Promise<Task[]> {
  const cleanParams: Record<string, string> = {};
  if (params.status) cleanParams.status = params.status;
  if (params.priority) cleanParams.priority = params.priority;
  if (params.search?.trim()) cleanParams.search = params.search.trim();
  if (params.sort_by) cleanParams.sort_by = params.sort_by;
  if (params.sort_order) cleanParams.sort_order = params.sort_order;

  const { data } = await apiClient.get<Task[]>('/tasks', { params: cleanParams });
  return data;
}

export async function createTask(payload: TaskCreatePayload): Promise<Task> {
  const { data } = await apiClient.post<Task>('/tasks', payload);
  return data;
}

export async function updateTask(taskId: string, payload: TaskUpdatePayload): Promise<Task> {
  const { data } = await apiClient.patch<Task>(`/tasks/${taskId}`, payload);
  return data;
}

export async function deleteTask(taskId: string): Promise<void> {
  await apiClient.delete(`/tasks/${taskId}`);
}