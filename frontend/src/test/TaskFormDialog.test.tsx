import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { TaskFormDialog } from '../components/TaskFormDialog';
import type { Task } from '../types/api';

describe('TaskFormDialog', () => {
  it('blocks submission when title is blank whitespace', async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();

    render(
      <TaskFormDialog
        open
        initialTask={null}
        submitting={false}
        serverError={null}
        onClose={vi.fn()}
        onSubmit={onSubmit}
      />,
    );

    await user.type(screen.getByLabelText(/title/i), '   ');
    await user.click(screen.getByRole('button', { name: /create task/i }));

    expect(screen.getByText(/task title is required/i)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('submits trimmed task payload on create', async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();

    render(
      <TaskFormDialog
        open
        initialTask={null}
        submitting={false}
        serverError={null}
        onClose={vi.fn()}
        onSubmit={onSubmit}
      />,
    );

    await user.type(screen.getByLabelText(/title/i), '  Run ANOVA analysis  ');
    await user.type(screen.getByLabelText(/description/i), 'Check p-values');
    await user.click(screen.getByRole('button', { name: /create task/i }));

    expect(onSubmit).toHaveBeenCalledWith({
      title: 'Run ANOVA analysis',
      description: 'Check p-values',
      status: 'todo',
      priority: 'medium',
    });
  });

  it('prefills existing task fields in edit mode and displays server errors', () => {
    const existingTask: Task = {
      id: '11111111-1111-1111-1111-111111111111',
      user_id: '22222222-2222-2222-2222-222222222222',
      title: 'Existing experiment',
      description: 'Baseline run',
      status: 'in-progress',
      priority: 'high',
      created_at: '2026-12-01T10:00:00Z',
      completed_at: null,
    };

    render(
      <TaskFormDialog
        open
        initialTask={existingTask}
        submitting={false}
        serverError="Validation failed on server"
        onClose={vi.fn()}
        onSubmit={vi.fn()}
      />,
    );

    expect(screen.getByText('Edit Task')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Existing experiment')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Baseline run')).toBeInTheDocument();
    expect(screen.getByText('Validation failed on server')).toBeInTheDocument();
  });
});