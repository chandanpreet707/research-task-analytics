import { apiClient } from './client';
import type { ForecastResponse, StatsResponse } from '../types/api';

export async function fetchStats(): Promise<StatsResponse> {
  const { data } = await apiClient.get<StatsResponse>('/stats');
  return data;
}

export async function fetchForecast(): Promise<ForecastResponse> {
  const { data } = await apiClient.get<ForecastResponse>('/forecast');
  return data;
}