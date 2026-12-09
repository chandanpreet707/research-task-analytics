import { Box, Paper, Skeleton, Stack, Typography } from '@mui/material';
import type { ReactNode } from 'react';

interface KpiCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: ReactNode;
  loading?: boolean;
  tone?: 'indigo' | 'green' | 'amber' | 'slate' | 'teal';
}

const tones = {
  indigo: { bg: '#EAF6FF', fg: '#0069B5' },
  green: { bg: '#e9f8ef', fg: '#15803d' },
  amber: { bg: '#fff4df', fg: '#a16207' },
  slate: { bg: '#eef2f7', fg: '#475569' },
  teal: { bg: '#e5f6f4', fg: '#0f766e' },
};

export function KpiCard({ title, value, subtitle, icon, loading = false, tone = 'indigo' }: KpiCardProps) {
  return (
    <Paper variant="outlined" sx={{ p: 2.25, minWidth: 0, height: '100%', borderRadius: 2, boxShadow: '0 2px 6px rgba(25,35,60,0.025)' }}>
      <Stack spacing={1.25}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600 }}>{title}</Typography>
          <Box sx={{ display: 'flex', p: 0.75, flexShrink: 0, borderRadius: 2, bgcolor: tones[tone].bg, color: tones[tone].fg, '& svg': { fontSize: 19 } }}>{icon}</Box>
        </Stack>
        {loading ? <Skeleton variant="text" width={88} height={36} /> : (
          <Typography variant="h4" sx={{ fontSize: '1.85rem', fontVariantNumeric: 'tabular-nums', overflowWrap: 'anywhere' }}>{value}</Typography>
        )}
        {subtitle && <Typography variant="caption" color="text.secondary">{subtitle}</Typography>}
      </Stack>
    </Paper>
  );
}
