'use client';

import { useState } from 'react';
import Grid from '@mui/material/Grid';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Tabs from '@mui/material/Tabs';
import Tab from '@mui/material/Tab';
import Box from '@mui/material/Box';
import DashboardLayout from '@/components/DashboardLayout';
import KPICard from '@/components/KPICard';
import { SalesChart } from '@/components/Charts';
import InstagramStats from '@/components/InstagramStats';
import InstagramCompetitors from '@/components/InstagramCompetitors';
import { kpiData, salesHistoryData, campaignPerformanceData, recentActivity } from '@/data/mockData';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemText from '@mui/material/ListItemText';
import ListItemAvatar from '@mui/material/ListItemAvatar';
import Avatar from '@mui/material/Avatar';
import ImageIcon from '@mui/icons-material/Image';
import InstagramIcon from '@mui/icons-material/Instagram';
import PeopleIcon from '@mui/icons-material/People';
import DashboardIcon from '@mui/icons-material/Dashboard';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`dashboard-tabpanel-${index}`}
      aria-labelledby={`dashboard-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ py: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

export default function Dashboard() {
  const [tabValue, setTabValue] = useState(0);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  return (
    <DashboardLayout>
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs 
          value={tabValue} 
          onChange={handleTabChange} 
          aria-label="dashboard tabs"
          variant="scrollable"
          scrollButtons="auto"
        >
          <Tab icon={<DashboardIcon />} iconPosition="start" label="Overview" />
          <Tab icon={<InstagramIcon />} iconPosition="start" label="Instagram" />
          <Tab icon={<PeopleIcon />} iconPosition="start" label="Competitors" />
        </Tabs>
      </Box>

      {/* Overview Tab */}
      <TabPanel value={tabValue} index={0}>
        <Grid container spacing={3}>
          {/* KPI Cards */}
          {kpiData.map((kpi) => (
            <Grid size={{ xs: 12, md: 3 }} key={kpi.id}>
              <KPICard title={kpi.title} value={kpi.value} trend={kpi.trend} color={kpi.color} />
            </Grid>
          ))}

          {/* Main Chart - Sales History */}
          <Grid size={{ xs: 12, md: 8 }}>
            <Paper
              sx={{
                p: 2,
                display: 'flex',
                flexDirection: 'column',
                height: 360,
              }}
            >
              <Typography component="h2" variant="h6" color="primary" gutterBottom>
                Sales & Traffic Overview
              </Typography>
              <SalesChart data={salesHistoryData} dataKey1="sales" dataKey2="traffic" xKey="month" type="line" />
            </Paper>
          </Grid>

          {/* Recent Activity Feed */}
          <Grid size={{ xs: 12, md: 4 }}>
            <Paper
              sx={{
                p: 2,
                display: 'flex',
                flexDirection: 'column',
                height: 360,
                overflow: 'auto',
              }}
            >
               <Typography component="h2" variant="h6" color="primary" gutterBottom>
                Recent Activity
              </Typography>
              <List sx={{ width: '100%', maxWidth: 360, bgcolor: 'background.paper' }}>
                {recentActivity.map((activity) => (
                  <ListItem key={activity.id}>
                    <ListItemAvatar>
                      <Avatar>
                        <ImageIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText primary={activity.user} secondary={`${activity.action} - ${activity.time}`} />
                  </ListItem>
                ))}
              </List>
            </Paper>
          </Grid>

          {/* Secondary Chart - Campaign Performance */}
          <Grid size={{ xs: 12 }}>
            <Paper
              sx={{
                p: 2,
                display: 'flex',
                flexDirection: 'column',
                height: 360,
              }}
            >
              <Typography component="h2" variant="h6" color="primary" gutterBottom>
                Campaign Performance
              </Typography>
              <SalesChart data={campaignPerformanceData} dataKey1="value" xKey="name" type="bar" />
            </Paper>
          </Grid>
        </Grid>
      </TabPanel>

      {/* Instagram Tab */}
      <TabPanel value={tabValue} index={1}>
        <InstagramStats />
      </TabPanel>

      {/* Competitors Tab */}
      <TabPanel value={tabValue} index={2}>
        <InstagramCompetitors />
      </TabPanel>
    </DashboardLayout>
  );
}
