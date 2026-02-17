import * as React from 'react';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Typography from '@mui/material/Typography';
import { Box } from '@mui/material';

interface KPICardProps {
  title: string;
  value: string;
  trend: string;
  color?: string;
}

export default function KPICard({ title, value, trend }: KPICardProps) {
  const isPositive = trend.startsWith('+');

  return (
    <Card sx={{ minWidth: 200, height: '100%', borderRadius: 2, boxShadow: 3 }}>
      <CardContent>
        <Typography sx={{ fontSize: 14 }} color="text.secondary" gutterBottom>
          {title}
        </Typography>
        <Typography variant="h4" component="div" sx={{ fontWeight: 'bold', mb: 1 }}>
          {value}
        </Typography>
        <Box display="flex" alignItems="center">
          <Typography 
            variant="body2" 
            sx={{ 
              color: isPositive ? 'success.main' : 'error.main', 
              fontWeight: 'bold', 
              mr: 1 
            }}
          >
            {trend}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            vs last month
          </Typography>
        </Box>
      </CardContent>
    </Card>
  );
}
