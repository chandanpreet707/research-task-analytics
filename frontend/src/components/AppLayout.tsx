import { useState } from 'react';
import {
  AppBar,
  Avatar,
  Box,
  Button,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
} from '@mui/material';
import AnalyticsOutlinedIcon from '@mui/icons-material/AnalyticsOutlined';
import AssignmentOutlinedIcon from '@mui/icons-material/AssignmentOutlined';
import DashboardOutlinedIcon from '@mui/icons-material/DashboardOutlined';
import LogoutOutlinedIcon from '@mui/icons-material/LogoutOutlined';
import MenuIcon from '@mui/icons-material/Menu';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const DRAWER_WIDTH = 224;

const NAV_ITEMS = [
  { label: 'Overview', path: '/', icon: <DashboardOutlinedIcon /> },
  { label: 'Tasks', path: '/tasks', icon: <AssignmentOutlinedIcon /> },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const drawerContent = (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Toolbar sx={{ gap: 1.25 }}>
        <Box sx={{ display: 'grid', placeItems: 'center', width: 34, height: 34, borderRadius: 1.5, bgcolor: 'primary.main', color: 'primary.contrastText', flexShrink: 0 }}><AnalyticsOutlinedIcon fontSize="small" /></Box>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, fontSize: 14, lineHeight: 1.3 }}>
          Research Analytics
        </Typography>
      </Toolbar>
      <Divider />
      <Typography variant="caption" sx={{ px: 2.5, pt: 2.5, color: 'text.secondary', fontWeight: 600, letterSpacing: '0.06em' }}>WORKSPACE</Typography>
      <List sx={{ px: 1.5, py: 1, flexGrow: 1 }}>
        {NAV_ITEMS.map((item) => {
          const selected = location.pathname === item.path;
          return (
            <ListItemButton
              key={item.path}
              selected={selected}
              onClick={() => {
                navigate(item.path);
                setMobileOpen(false);
              }}
              sx={{ borderRadius: 1.25, minHeight: 42, mb: 0.5, color: 'text.secondary', '&.Mui-selected': { bgcolor: '#EAF6FF', color: '#005C9E', '& .MuiListItemIcon-root': { color: 'inherit' }, '&:hover': { bgcolor: '#D9EEFF' } } }}
            >
              <ListItemIcon sx={{ minWidth: 34, color: 'inherit', '& svg': { fontSize: 20 } }}>{item.icon}</ListItemIcon>
              <ListItemText primary={item.label} slotProps={{ primary: { variant: 'body2', sx: { fontWeight: selected ? 650 : 500 } } }} />
            </ListItemButton>
          );
        })}
      </List>
      <Divider />
      <Box sx={{ p: 2 }}>
        <Avatar sx={{ width: 32, height: 32, bgcolor: '#EAF6FF', color: '#005C9E', fontSize: 14, fontWeight: 700, mb: 1 }}>{user?.email?.charAt(0).toUpperCase() || 'R'}</Avatar>
        <Typography
          variant="caption"
          color="text.secondary"
          noWrap
          sx={{ display: 'block' }}
        >
          Signed in as
        </Typography>
        <Typography variant="body2" noWrap sx={{ fontWeight: 500, mb: 1.5 }}>
          {user?.email}
        </Typography>
        <Button
          variant="text"
          color="inherit"
          size="small"
          fullWidth
          startIcon={<LogoutOutlinedIcon />}
          onClick={logout}
        >
          Sign Out
        </Button>
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', bgcolor: 'background.default' }}>
      <AppBar
        position="fixed"
        color="inherit"
        elevation={0}
        sx={{
          width: { md: `calc(100% - ${DRAWER_WIDTH}px)` },
          ml: { md: `${DRAWER_WIDTH}px` },
          border: 0,
          borderBottom: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
        }}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            edge="start"
            aria-label="Open navigation menu"
            onClick={() => setMobileOpen(true)}
            sx={{ mr: 2, display: { md: 'none' } }}
          >
            <MenuIcon />
          </IconButton>
          <Typography variant="body2" noWrap sx={{ flexGrow: 1, color: 'text.secondary' }}>
            Workspace / {NAV_ITEMS.find((i) => i.path === location.pathname)?.label ?? 'Overview'}
          </Typography>
        </Toolbar>
      </AppBar>

      <Box component="nav" sx={{ width: { md: DRAWER_WIDTH }, flexShrink: { md: 0 } }}>
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            display: { xs: 'block', md: 'none' },
            '& .MuiDrawer-paper': { width: DRAWER_WIDTH, boxSizing: 'border-box' },
          }}
        >
          {drawerContent}
        </Drawer>
        <Drawer
          variant="permanent"
          open
          sx={{
            display: { xs: 'none', md: 'block' },
            '& .MuiDrawer-paper': {
              width: DRAWER_WIDTH,
              boxSizing: 'border-box',
              borderRight: '1px solid',
              borderColor: 'divider',
            },
          }}
        >
          {drawerContent}
        </Drawer>
      </Box>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: { xs: 2, sm: 3, xl: 4 },
          minWidth: 0,
          width: 0,
          mt: { xs: '56px', sm: '64px' },
        }}
      >
        <Outlet />
      </Box>
    </Box>
  );
}