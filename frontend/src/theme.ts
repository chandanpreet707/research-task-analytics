import { createTheme } from '@mui/material/styles';

export const appTheme = createTheme({
  palette: {
    mode: 'light',
    primary: { main: '#0096FF', light: '#65C1FF', dark: '#005C9E', contrastText: '#ffffff' },
    secondary: { main: '#0d9488' },
    success: { main: '#15803d' },
    warning: { main: '#b45309' },
    error: { main: '#be123c' },
    info: { main: '#0069B5' },
    background: { default: '#f8f9fc', paper: '#ffffff' },
    text: { primary: '#182035', secondary: '#58657a' },
    divider: '#e5e9f2',
  },
  typography: {
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    fontSize: 13,
    h4: { fontWeight: 700, letterSpacing: '-0.035em' },
    h5: { fontWeight: 700, fontSize: '1.7rem', letterSpacing: '-0.035em' },
    h6: { fontWeight: 650, fontSize: '1rem', letterSpacing: '-0.015em' },
    subtitle1: { fontWeight: 600 },
    body2: { lineHeight: 1.6 },
    button: { fontWeight: 600 },
  },
  shape: { borderRadius: 8 },
  components: {
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { outlined: { borderColor: '#e5e9f2' } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          textTransform: 'none',
          borderRadius: 8,
          fontWeight: 600,
          boxShadow: 'none',
          '&:hover': { boxShadow: 'none' },
          '&.MuiButton-contained.MuiButton-colorPrimary:not(.Mui-disabled)': {
            backgroundColor: '#006FC4',
            color: '#ffffff',
          },
          '&.MuiButton-contained.MuiButton-colorPrimary:not(.Mui-disabled):hover': {
            backgroundColor: '#005C9E',
            color: '#ffffff',
          },
          '&.MuiButton-text.MuiButton-colorPrimary:not(.Mui-disabled), &.MuiButton-outlined.MuiButton-colorPrimary:not(.Mui-disabled)': {
            color: '#0069B5',
          },
          '&.MuiButton-outlined.MuiButton-colorPrimary:not(.Mui-disabled)': {
            borderColor: '#B6E0FF',
          },
        },
      },
    },
    MuiOutlinedInput: {
      styleOverrides: {
        root: { backgroundColor: '#ffffff', borderRadius: 8 },
        notchedOutline: { borderColor: '#dce1eb' },
      },
    },
    MuiChip: {
      styleOverrides: { root: { fontWeight: 600, borderRadius: 6, '&.MuiChip-sizeSmall .MuiChip-label': { paddingLeft: 8, paddingRight: 8 } } },
    },
    MuiDialog: { styleOverrides: { paper: { borderRadius: 16 } } },
    MuiTooltip: { styleOverrides: { tooltip: { fontSize: '0.75rem', backgroundColor: '#263249' } } },
  },
});
