export type TaskStatus = 'todo' | 'in-progress' | 'done';
export type TaskPriority = 'low' | 'medium' | 'high';
export type TaskSortBy = 'created_at' | 'completed_at' | 'priority' | 'status' | 'title';
export type SortOrder = 'asc' | 'desc';

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Task {
  id: string;
  user_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  created_at: string;
  completed_at: string | null;
}

export interface TaskCreatePayload {
  title: string;
  description?: string | null;
  status: TaskStatus;
  priority: TaskPriority;
}

export interface TaskUpdatePayload {
  title?: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority;
}

export interface StatsResponse {
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  average_completion_time_hours: number | null;
  status_breakdown: {
    todo: number;
    in_progress: number;
    done: number;
  };
  priority_breakdown: {
    low: number;
    medium: number;
    high: number;
  };
}

export interface DailyCompletionCount {
  date: string;
  completed_count: number;
}

export interface DailyForecastPrediction {
  date: string;
  predicted_completions: number;
}

export interface ForecastResponse {
  window_days: number;
  horizon_days: number;
  window_start_utc: string;
  window_end_utc: string;
  daily_moving_average: number;
  predicted_7_day_total: number;
  methodology: string;
  historical_daily: DailyCompletionCount[];
  daily_predictions: DailyForecastPrediction[];
}