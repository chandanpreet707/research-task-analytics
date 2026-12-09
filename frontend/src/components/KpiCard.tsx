import { Box, Paper, Skeleton, Stack, Typography } from '@mui/material';
import type { ReactNode } from 'react';

interface KpiCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: ReactNode;
  loading?: boolean;
}

export function KpiCard({ title, value, subtitle, icon, loading = false }: KpiCardProps) {
  return (
    <Paper variant="outlined" sx={{ p: 2, minWidth: 0, height: '100%' }}>
      <Stack spacing={1.25}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600 }}>{title}</Typography>
          <Box sx={{ display: 'flex', p: 0.75, flexShrink: 0, borderRadius: 2, bgcolor: 'action.hover', color: 'primary.main', '& svg': { fontSize: 19 } }}>{icon}</Box>
        </Stack>
        {loading ? <Skeleton variant="text" width={88} height={36} /> : (
          <Typography variant="h4" sx={{ fontSize: '1.75rem', fontVariantNumeric: 'tabular-nums', overflowWrap: 'anywhere' }}>{value}</Typography>
        )}
        {subtitle && <Typography variant="caption" color="text.secondary">{subtitle}</Typography>}
      </Stack>
    </Paper>
  );
}
