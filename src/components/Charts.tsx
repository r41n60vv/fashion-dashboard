import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { useTheme } from '@mui/material/styles';

interface ChartProps<T extends Record<string, string | number>> {
  data: T[];
  dataKey1: keyof T;
  dataKey2?: keyof T;
  xKey: keyof T;
  type?: 'line' | 'bar';
}

export const SalesChart = <T extends Record<string, string | number>>({ 
  data, 
  dataKey1, 
  dataKey2, 
  xKey, 
  type = 'line' 
}: ChartProps<T>) => {
  const theme = useTheme();

  return (
    <ResponsiveContainer width="100%" height={300}>
      {type === 'line' ? (
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={theme.palette.divider} />
          <XAxis dataKey={xKey as string} axisLine={false} tickLine={false} />
          <YAxis axisLine={false} tickLine={false} />
          <Tooltip 
            contentStyle={{ backgroundColor: theme.palette.background.paper, borderRadius: 8 }} 
            itemStyle={{ color: theme.palette.text.primary }}
          />
          <Legend />
          <Line 
            type="monotone" 
            dataKey={dataKey1 as string} 
            stroke={theme.palette.primary.main} 
            strokeWidth={3} 
            dot={{ r: 4 }} 
            activeDot={{ r: 8 }} 
          />
          {dataKey2 && (
            <Line 
              type="monotone" 
              dataKey={dataKey2 as string} 
              stroke={theme.palette.secondary.main} 
              strokeWidth={3} 
              dot={{ r: 4 }} 
            />
          )}
        </LineChart>
      ) : (
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey={xKey as string} />
          <YAxis />
          <Tooltip />
          <Legend />
          <Bar 
            dataKey={dataKey1 as string} 
            fill={theme.palette.primary.main} 
            radius={[4, 4, 0, 0]} 
          />
          {dataKey2 && (
            <Bar 
              dataKey={dataKey2 as string} 
              fill={theme.palette.secondary.main} 
              radius={[4, 4, 0, 0]} 
            />
          )}
        </BarChart>
      )}
    </ResponsiveContainer>
  );
};
