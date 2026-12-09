import { useAuth } from '../context/AuthContext';
import {
  Alert,
  Box,
  Button,
  Paper,
  Skeleton,
  Stack,
  Typography,
} from '@mui/material';
import AssignmentTurnedInOutlinedIcon from '@mui/icons-material/AssignmentTurnedInOutlined';
import FormatListBulletedOutlinedIcon from '@mui/icons-material/FormatListBulletedOutlined';
import HourglassEmptyOutlinedIcon from '@mui/icons-material/HourglassEmptyOutlined';
import ScheduleOutlinedIcon from '@mui/icons-material/ScheduleOutlined';
import TrendingUpOutlinedIcon from '@mui/icons-material/TrendingUpOutlined';
import { BarChart, LineChart } from '@mui/x-charts';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { fetchForecast, fetchStats } from '../api/analytics';
import { extractApiError } from '../api/client';
import { KpiCard } from '../components/KpiCard';

function formatShortDate(isoDate: string): string {
  const [, month, day] = isoDate.split('-');
  return `${month}/${day}`;
}

export function DashboardPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const userId = user?.id;

  const statsQuery = useQuery({
    queryKey: ['stats', userId],
    queryFn: fetchStats,
  });

  const forecastQuery = useQuery({
    queryKey: ['forecast', userId],
    queryFn: fetchForecast,
  });

  const isLoading = statsQuery.isLoading || forecastQuery.isLoading;
  const error = statsQuery.error || forecastQuery.error;

  const stats = statsQuery.data;
  const forecast = forecastQuery.data;

  const avgHoursDisplay =
    stats?.average_completion_time_hours !== null &&
    stats?.average_completion_time_hours !== undefined
      ? `${stats.average_completion_time_hours.toFixed(1)} hrs`
      : 'N/A';

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={2}
        sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}
      >
        <Box>
          <Typography variant="h5">Research overview</Typography>
          <Typography variant="body2" color="text.secondary">
            Track your research workload and upcoming completions.
          </Typography>
        </Box>
        <Button variant="contained" onClick={() => navigate('/tasks')}>
          Manage Tasks
        </Button>
      </Stack>

      {error && (
        <Alert
          severity="error"
          action={
            <Button
              color="inherit"
              size="small"
              onClick={() => {
                statsQuery.refetch();
                forecastQuery.refetch();
              }}
            >
              Retry
            </Button>
          }
        >
          {extractApiError(error, 'Failed to load analytics data.')}
        </Alert>
      )}

      {/* KPI Cards */}
      <Box
        sx={{
          display: 'grid',
          gap: 2,
          gridTemplateColumns: {
            xs: '1fr',
            sm: 'repeat(auto-fit, minmax(min(100%, 170px), 1fr))',
          },
        }}
      >
        <KpiCard
          title="Total Tasks"
          value={stats?.total_tasks ?? 0}
          subtitle="All tracked research tasks"
          icon={<FormatListBulletedOutlinedIcon />}
          loading={isLoading}
        />
        <KpiCard
          title="Completed"
          tone="green"
          value={stats?.completed_tasks ?? 0}
          subtitle="Marked as done"
          icon={<AssignmentTurnedInOutlinedIcon />}
          loading={isLoading}
        />
        <KpiCard
          title="Pending"
          tone="amber"
          value={stats?.pending_tasks ?? 0}
          subtitle="Todo & in-progress"
          icon={<HourglassEmptyOutlinedIcon />}
          loading={isLoading}
        />
        <KpiCard
          title="Avg. completion time"
          tone="slate"
          value={avgHoursDisplay}
          subtitle="Created to completed"
          icon={<ScheduleOutlinedIcon />}
          loading={isLoading}
        />
        <KpiCard
          title="7-day forecast"
          tone="teal"
          value={forecast ? forecast.predicted_7_day_total.toFixed(1) : '0.0'}
          subtitle={
            forecast
              ? `${forecast.daily_moving_average.toFixed(2)} / day (28d avg)`
              : 'Expected completions'
          }
          icon={<TrendingUpOutlinedIcon />}
          loading={isLoading}
        />
      </Box>

      {/* Empty state if user has no tasks */}
      {!isLoading && !error && stats && stats.total_tasks === 0 ? (
        <Paper sx={{ p: 4, textAlign: 'center' }}>
          <Typography variant="h6" sx={{ mb: 1 }}>
            No research tasks recorded yet
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Create and complete tasks to populate your completion trends and 7-day forecast.
          </Typography>
          <Button variant="contained" onClick={() => navigate('/tasks')}>
            Create Your First Task
          </Button>
        </Paper>
      ) : (
        <>
          {/* Historical & Forecast Charts */}
          <Box
            sx={{
              display: 'grid',
              gap: 2.5,
              gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 3fr) minmax(0, 2fr)' },
            }}
          >
            <Paper variant="outlined" sx={{ p: { xs: 2, sm: 2.5 }, minWidth: 0, borderRadius: 2 }}>
              <Typography variant="h6">Completion activity</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {forecast
                  ? `${forecast.window_start_utc} to ${forecast.window_end_utc} · UTC`
                  : 'Loading historical window...'}
              </Typography>
              {isLoading || !forecast ? (
                <Skeleton variant="rounded" height={280} />
              ) : (
                <BarChart
                  height={260}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      scaleType: 'band',
                      data: forecast.historical_daily.map((d) => formatShortDate(d.date)),
                      label: 'UTC Date',
                    },
                  ]}
                  yAxis={[{ min: 0, max: Math.max(1, ...forecast.historical_daily.map((d) => d.completed_count)), tickMinStep: 1 }]}
                  series={[
                    {
                      data: forecast.historical_daily.map((d) => d.completed_count),
                      label: 'Completed',
                      color: '#0096FF',
                    },
                  ]}
                />
              )}
            </Paper>

            <Paper variant="outlined" sx={{ p: { xs: 2, sm: 2.5 }, minWidth: 0, borderRadius: 2 }}>
              <Typography variant="h6">7-day completion forecast</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Projected daily completions using 28-day moving average
              </Typography>
              {isLoading || !forecast ? (
                <Skeleton variant="rounded" height={280} />
              ) : (
                <LineChart
                  height={260}
                  grid={{ horizontal: true }}
                  xAxis={[
                    {
                      scaleType: 'point',
                      data: forecast.daily_predictions.map((d) => formatShortDate(d.date)),
                      label: 'Forecast UTC Date',
                    },
                  ]}
                  yAxis={[{ min: 0, max: Math.max(1, ...forecast.daily_predictions.map((d) => d.predicted_completions)) }]}
                  series={[
                    {
                      data: forecast.daily_predictions.map((d) => d.predicted_completions),
                      label: 'Predicted / Day',
                      color: '#0d9488',
                    },
                  ]}
                />
              )}
              {forecast && (
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
                  {forecast.methodology}
                </Typography>
              )}
            </Paper>
          </Box>

          {/* Status & Priority Breakdowns */}
          <Box
            sx={{
              display: 'grid',
              gap: 2.5,
              gridTemplateColumns: { xs: '1fr', lg: 'repeat(2, minmax(0, 1fr))' },
            }}
          >
            <Paper variant="outlined" sx={{ p: { xs: 2, sm: 2.5 }, minWidth: 0, borderRadius: 2 }}>
              <Typography variant="h6" sx={{ mb: 1.5 }}>
                Tasks by status
              </Typography>
              {isLoading || !stats ? (
                <Skeleton variant="rounded" height={240} />
              ) : (
                <BarChart
                  height={220}
                  grid={{ horizontal: true }}
                  yAxis={[{ min: 0, tickMinStep: 1 }]}
                  xAxis={[{ scaleType: 'band', data: ['To Do', 'In Progress', 'Done'] }]}
                  series={[
                    {
                      data: [
                        stats.status_breakdown.todo,
                        stats.status_breakdown.in_progress,
                        stats.status_breakdown.done,
                      ],
                      label: 'Tasks',
                      color: '#0096FF',
                    },
                  ]}
                />
              )}
            </Paper>

            <Paper variant="outlined" sx={{ p: { xs: 2, sm: 2.5 }, minWidth: 0, borderRadius: 2 }}>
              <Typography variant="h6" sx={{ mb: 1.5 }}>
                Tasks by priority
              </Typography>
              {isLoading || !stats ? (
                <Skeleton variant="rounded" height={240} />
              ) : (
                <BarChart
                  height={220}
                  grid={{ horizontal: true }}
                  yAxis={[{ min: 0, tickMinStep: 1 }]}
                  xAxis={[{ scaleType: 'band', data: ['Low', 'Medium', 'High'] }]}
                  series={[
                    {
                      data: [
                        stats.priority_breakdown.low,
                        stats.priority_breakdown.medium,
                        stats.priority_breakdown.high,
                      ],
                      label: 'Tasks',
                      color: '#0d9488',
                    },
                  ]}
                />
              )}
            </Paper>
          </Box>
        </>
      )}
    </Stack>
  );
}