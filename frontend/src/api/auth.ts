import { apiClient } from './client';
import type { TokenResponse, User } from '../types/api';

export async function loginRequest(email: string, password: string): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>('/auth/login', { email, password });
  return data;
}

export async function registerRequest(email: string, password: string): Promise<User> {
  const { data } = await apiClient.post<User>('/auth/register', { email, password });
  return data;
}

export async function fetchCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<User>('/auth/me');
  return data;
}