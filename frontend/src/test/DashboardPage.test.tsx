import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as analyticsApi from '../api/analytics';
import { DashboardPage } from '../pages/DashboardPage';

vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: { id: 'test-user' } }) }));

vi.mock('@mui/x-charts', () => ({
  BarChart: () => <div data-testid="mock-bar-chart" />,
  LineChart: () => <div data-testid="mock-line-chart" />,
}));

function renderDashboard() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders KPI metrics and charts when analytics data loads', async () => {
    vi.spyOn(analyticsApi, 'fetchStats').mockResolvedValueOnce({
      total_tasks: 42,
      completed_tasks: 30,
      pending_tasks: 12,
      average_completion_time_hours: 14.5,
      status_breakdown: { todo: 7, in_progress: 5, done: 30 },
      priority_breakdown: { low: 10, medium: 20, high: 12 },
    });

    vi.spyOn(analyticsApi, 'fetchForecast').mockResolvedValueOnce({
      window_days: 28,
      horizon_days: 7,
      window_start_utc: '2026-11-10',
      window_end_utc: '2026-12-07',
      daily_moving_average: 1.5,
      predicted_7_day_total: 10.5,
      methodology: '28-day simple moving average',
      historical_daily: [{ date: '2026-12-07', completed_count: 2 }],
      daily_predictions: [{ date: '2026-12-08', predicted_completions: 1.5 }],
    });

    renderDashboard();

    expect(await screen.findByText('42')).toBeInTheDocument();
    expect(screen.getByText('30')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('14.5 hrs')).toBeInTheDocument();
    expect(screen.getByText('10.5')).toBeInTheDocument();
    expect(screen.getAllByTestId('mock-bar-chart')).toHaveLength(3);
    expect(screen.getByTestId('mock-line-chart')).toBeInTheDocument();
  });

  it('renders empty state when user has zero tasks', async () => {
    vi.spyOn(analyticsApi, 'fetchStats').mockResolvedValueOnce({
      total_tasks: 0,
      completed_tasks: 0,
      pending_tasks: 0,
      average_completion_time_hours: null,
      status_breakdown: { todo: 0, in_progress: 0, done: 0 },
      priority_breakdown: { low: 0, medium: 0, high: 0 },
    });

    vi.spyOn(analyticsApi, 'fetchForecast').mockResolvedValueOnce({
      window_days: 28,
      horizon_days: 7,
      window_start_utc: '2026-11-10',
      window_end_utc: '2026-12-07',
      daily_moving_average: 0,
      predicted_7_day_total: 0,
      methodology: '28-day simple moving average',
      historical_daily: [],
      daily_predictions: [],
    });

    renderDashboard();

    expect(await screen.findByText(/no research tasks recorded yet/i)).toBeInTheDocument();
    expect(screen.getByText('N/A')).toBeInTheDocument();
  });

  it('displays error banner with retry button when API request fails', async () => {
    vi.spyOn(analyticsApi, 'fetchStats').mockRejectedValueOnce(new Error('Service unavailable'));
    vi.spyOn(analyticsApi, 'fetchForecast').mockRejectedValueOnce(new Error('Service unavailable'));

    renderDashboard();

    expect(await screen.findByText(/service unavailable/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
  });
});