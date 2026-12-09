import { useAuth } from '../context/AuthContext';
import { useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  IconButton,
  InputAdornment,
  MenuItem,
  Paper,
  Snackbar,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutlined';
import EditOutlinedIcon from '@mui/icons-material/EditOutlined';
import { DataGrid, type GridColDef } from '@mui/x-data-grid';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { extractApiError } from '../api/client';
import { createTask, deleteTask, fetchTasks, updateTask } from '../api/tasks';
import { DeleteTaskDialog } from '../components/DeleteTaskDialog';
import { TaskFormDialog } from '../components/TaskFormDialog';
import type {
  SortOrder,
  Task,
  TaskCreatePayload,
  TaskPriority,
  TaskSortBy,
  TaskStatus,
} from '../types/api';

const STATUS_META: Record<TaskStatus, { label: string; bg: string; fg: string }> = {
  todo: { label: 'To Do', bg: '#eef2f7', fg: '#475569' },
  'in-progress': { label: 'In Progress', bg: '#EAF6FF', fg: '#005C9E' },
  done: { label: 'Done', bg: '#e9f8ef', fg: '#166534' },
};

const PRIORITY_META: Record<TaskPriority, { label: string; bg: string; fg: string }> = {
  low: { label: 'Low', bg: '#eef2f7', fg: '#475569' },
  medium: { label: 'Medium', bg: '#fff4df', fg: '#92400e' },
  high: { label: 'High', bg: '#ffe9ee', fg: '#9f1239' },
};

function formatDateTime(value: string | null): string {
  if (!value) return '—';
  return new Date(value).toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function TimestampCell({ value }: { value: string | null }) {
  if (!value) return <Typography variant="body2" color="text.secondary">—</Typography>;
  const date = new Date(value);
  return (
    <Tooltip title={formatDateTime(value)}>
      <Stack spacing={0} sx={{ height: '100%', justifyContent: 'center', alignItems: 'flex-start' }}>
        <Typography variant="body2" sx={{ lineHeight: 1.4, whiteSpace: 'nowrap' }}>
          {date.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1.4 }}>
          {date.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}
        </Typography>
      </Stack>
    </Tooltip>
  );
}

export function TasksPage() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const userId = user?.id;

  // Filter & sort controls
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<TaskStatus | ''>('');
  const [priorityFilter, setPriorityFilter] = useState<TaskPriority | ''>('');
  const [sortBy, setSortBy] = useState<TaskSortBy>('created_at');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');

  // Dialog & notification state
  const [formOpen, setFormOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [deletingTask, setDeletingTask] = useState<Task | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error';
  }>({ open: false, message: '', severity: 'success' });

  const tasksQuery = useQuery({
    queryKey: ['tasks', userId, { statusFilter, priorityFilter, search, sortBy, sortOrder }],
    queryFn: () =>
      fetchTasks({
        status: statusFilter,
        priority: priorityFilter,
        search,
        sort_by: sortBy,
        sort_order: sortOrder,
      }),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ['tasks', userId] });
    queryClient.invalidateQueries({ queryKey: ['stats', userId] });
    queryClient.invalidateQueries({ queryKey: ['forecast', userId] });
  };

  const createMutation = useMutation({
    mutationFn: (payload: TaskCreatePayload) => createTask(payload),
    onSuccess: () => {
      invalidateAll();
      setFormOpen(false);
      setFormError(null);
      setSnackbar({ open: true, message: 'Task created successfully.', severity: 'success' });
    },
    onError: (err) => {
      setFormError(extractApiError(err, 'Failed to create task.'));
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: TaskCreatePayload }) =>
      updateTask(id, payload),
    onSuccess: () => {
      invalidateAll();
      setFormOpen(false);
      setEditingTask(null);
      setFormError(null);
      setSnackbar({ open: true, message: 'Task updated successfully.', severity: 'success' });
    },
    onError: (err) => {
      setFormError(extractApiError(err, 'Failed to update task.'));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (taskId: string) => deleteTask(taskId),
    onSuccess: () => {
      invalidateAll();
      setDeletingTask(null);
      setSnackbar({ open: true, message: 'Task deleted.', severity: 'success' });
    },
    onError: (err) => {
      setDeletingTask(null);
      setSnackbar({
        open: true,
        message: extractApiError(err, 'Failed to delete task.'),
        severity: 'error',
      });
    },
  });

  const columns = useMemo<GridColDef<Task>[]>(
    () => [
      {
        field: 'title',
        headerName: 'Title',
        flex: 1.5,
        minWidth: 170,
      },
      {
        field: 'actions',
        headerName: 'Actions',
        width: 100,
        sortable: false,
        filterable: false,
        renderCell: (params) => (
          <Stack direction="row" spacing={0.5} sx={{ alignItems: 'center', height: '100%' }}>
            <Tooltip title="Edit task">
              <IconButton
                size="small"
                aria-label={`Edit ${params.row.title}`}
                onClick={() => {
                  setEditingTask(params.row);
                  setFormError(null);
                  setFormOpen(true);
                }}
              >
                <EditOutlinedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Delete task">
              <IconButton
                size="small"
                color="error"
                aria-label={`Delete ${params.row.title}`}
                onClick={() => setDeletingTask(params.row)}
              >
                <DeleteOutlineIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Stack>
        ),
      },
      {
        field: 'status',
        headerName: 'Status',
        width: 120,
        renderCell: (params) => {
          const meta = STATUS_META[params.row.status];
          return <Chip label={meta.label} size="small" sx={{ bgcolor: meta.bg, color: meta.fg }} />;
        },
      },
      {
        field: 'priority',
        headerName: 'Priority',
        width: 95,
        renderCell: (params) => {
          const meta = PRIORITY_META[params.row.priority];
          return <Chip label={meta.label} size="small" sx={{ bgcolor: meta.bg, color: meta.fg }} />;
        },
      },
      {
        field: 'created_at',
        headerName: 'Created',
        width: 145,
        valueFormatter: (value: string) => formatDateTime(value),
        renderCell: (params) => <TimestampCell value={params.row.created_at} />,
      },
      {
        field: 'completed_at',
        headerName: 'Completed',
        width: 145,
        valueFormatter: (value: string | null) => formatDateTime(value),
        renderCell: (params) => <TimestampCell value={params.row.completed_at} />,
      },

    ],
    [],
  );

  const handleOpenCreate = () => {
    setEditingTask(null);
    setFormError(null);
    setFormOpen(true);
  };

  const handleFormSubmit = (payload: TaskCreatePayload) => {
    if (editingTask) {
      updateMutation.mutate({ id: editingTask.id, payload });
    } else {
      createMutation.mutate(payload);
    }
  };

  const hasFilters = Boolean(search || statusFilter || priorityFilter);

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={2}
        sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}
      >
        <Box>
          <Typography variant="h5">Research tasks</Typography>
          <Typography variant="body2" color="text.secondary">
            Organize, track and manage your research activities.
          </Typography>
        </Box>
        <Button variant="contained" startIcon={<AddIcon />} onClick={handleOpenCreate}>
          New Task
        </Button>
      </Stack>

      {/* Filter & Sort Controls */}
      <Paper variant="outlined" sx={{ p: 2, minWidth: 0, borderRadius: 2 }}>
        <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))', lg: 'minmax(180px, 2fr) repeat(4, minmax(110px, 1fr))' }, alignItems: 'center' }}>
          <TextField
            label="Search tasks"
            placeholder="Title or description..."
            slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchOutlinedIcon fontSize="small" color="action" /></InputAdornment> } }}
            size="small"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            fullWidth
          />
          <TextField
            select
            label="Status"
            size="small"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as TaskStatus | '')}
            fullWidth
          >
            <MenuItem value="">All Statuses</MenuItem>
            <MenuItem value="todo">To Do</MenuItem>
            <MenuItem value="in-progress">In Progress</MenuItem>
            <MenuItem value="done">Done</MenuItem>
          </TextField>
          <TextField
            select
            label="Priority"
            size="small"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value as TaskPriority | '')}
            fullWidth
          >
            <MenuItem value="">All Priorities</MenuItem>
            <MenuItem value="low">Low</MenuItem>
            <MenuItem value="medium">Medium</MenuItem>
            <MenuItem value="high">High</MenuItem>
          </TextField>
          <TextField
            select
            label="Sort By"
            size="small"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as TaskSortBy)}
            fullWidth
          >
            <MenuItem value="created_at">Created Date</MenuItem>
            <MenuItem value="completed_at">Completed Date</MenuItem>
            <MenuItem value="priority">Priority</MenuItem>
            <MenuItem value="status">Status</MenuItem>
            <MenuItem value="title">Title</MenuItem>
          </TextField>
          <TextField
            select
            label="Order"
            size="small"
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value as SortOrder)}
            fullWidth
          >
            <MenuItem value="desc">Desc</MenuItem>
            <MenuItem value="asc">Asc</MenuItem>
          </TextField>
          {hasFilters && (
            <Button
              size="small"
              onClick={() => {
                setSearch('');
                setStatusFilter('');
                setPriorityFilter('');
              }}
            >
              Reset
            </Button>
          )}
        </Box>
      </Paper>

      {tasksQuery.error && (
        <Alert severity="error">
          {extractApiError(tasksQuery.error, 'Unable to load tasks.')}
        </Alert>
      )}

      {/* MUI X Data Grid */}
      <Paper variant="outlined" sx={{ p: 0, minWidth: 0, overflow: 'hidden', borderRadius: 2 }}>
        <Box sx={{ height: Math.min(620, Math.max(260, 112 + Math.min(tasksQuery.data?.length ?? 0, 10) * 60)), width: '100%', minWidth: 0 }}>
          <DataGrid
            rows={tasksQuery.data ?? []}
            columns={columns}
            loading={tasksQuery.isLoading}
            disableRowSelectionOnClick
            disableColumnSorting
            rowHeight={60}
            pageSizeOptions={[10, 25, 50]}
            initialState={{
              pagination: { paginationModel: { pageSize: 10, page: 0 } },
            }}
            sx={{ border: 0, '& .MuiDataGrid-columnHeader': { bgcolor: '#f8f9fc', color: 'text.secondary' }, '& .MuiDataGrid-columnHeaderTitle': { fontWeight: 600 }, '& .MuiDataGrid-cell': { borderColor: '#edf0f6' }, '& .MuiDataGrid-row:hover': { bgcolor: '#F3F9FF' } }}
          />
        </Box>
      </Paper>

      <TaskFormDialog
        open={formOpen}
        initialTask={editingTask}
        submitting={createMutation.isPending || updateMutation.isPending}
        serverError={formError}
        onClose={() => {
          setFormOpen(false);
          setEditingTask(null);
          setFormError(null);
        }}
        onSubmit={handleFormSubmit}
      />

      <DeleteTaskDialog
        task={deletingTask}
        deleting={deleteMutation.isPending}
        onClose={() => setDeletingTask(null)}
        onConfirm={() => {
          if (deletingTask) deleteMutation.mutate(deletingTask.id);
        }}
      />

      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={() => setSnackbar((prev) => ({ ...prev, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          severity={snackbar.severity}
          variant="filled"
          onClose={() => setSnackbar((prev) => ({ ...prev, open: false }))}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Stack>
  );
}