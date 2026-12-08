import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
} from '@mui/material';
import type { Task } from '../types/api';

interface DeleteTaskDialogProps {
  task: Task | null;
  deleting: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function DeleteTaskDialog({
  task,
  deleting,
  onClose,
  onConfirm,
}: DeleteTaskDialogProps) {
  return (
    <Dialog open={Boolean(task)} onClose={deleting ? undefined : onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Delete Task</DialogTitle>
      <DialogContent>
        <DialogContentText>
          Are you sure you want to permanently delete{' '}
          <strong>{task?.title}</strong>? If this task was completed, removing it will also update
          your historical completion analytics.
        </DialogContentText>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} disabled={deleting}>
          Cancel
        </Button>
        <Button color="error" variant="contained" onClick={onConfirm} disabled={deleting}>
          {deleting ? 'Deleting...' : 'Delete'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}