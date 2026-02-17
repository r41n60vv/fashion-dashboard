// Types
type ColorClass = 'text-green-600' | 'text-blue-600' | 'text-red-600' | 'text-gray-600';
type CampaignStatus = 'Active' | 'Scheduled' | 'Completed' | 'Draft';

export interface KPIData {
  id: string;
  title: string;
  value: string;
  trend: string;
  color: ColorClass;
}

export interface SalesData {
  month: string;
  sales: number;
  traffic: number;
  [key: string]: string | number;
}

export interface CampaignData {
  name: string;
  value: number;
  [key: string]: string | number;
}

export interface Activity {
  id: number;
  user: string;
  action: string;
  time: string;
}

export interface Campaign {
  id: number;
  name: string;
  status: CampaignStatus;
  reach: string;
  conversion: string;
}

export interface Notification {
  id: number;
  message: string;
  time: string;
  read: boolean;
}

// KPI Data
export const kpiData: KPIData[] = [
  { id: 'revenue', title: "Total Revenue", value: "$450,230", trend: "+12.5%", color: "text-green-600" },
  { id: 'social', title: "Social Reach", value: "1.2M", trend: "+5.3%", color: "text-blue-600" },
  { id: 'engagement', title: "Engagement Rate", value: "4.8%", trend: "-0.2%", color: "text-red-600" },
  { id: 'campaigns', title: "Active Campaigns", value: "12", trend: "+2", color: "text-gray-600" },
];

// Sales History
export const salesHistoryData: SalesData[] = [
  { month: 'Jan', sales: 4000, traffic: 2400 },
  { month: 'Feb', sales: 3000, traffic: 1398 },
  { month: 'Mar', sales: 2000, traffic: 9800 },
  { month: 'Apr', sales: 2780, traffic: 3908 },
  { month: 'May', sales: 1890, traffic: 4800 },
  { month: 'Jun', sales: 2390, traffic: 3800 },
  { month: 'Jul', sales: 3490, traffic: 4300 },
];

// Campaign Performance
export const campaignPerformanceData: CampaignData[] = [
  { name: 'Instagram', value: 400 },
  { name: 'TikTok', value: 300 },
  { name: 'Email', value: 300 },
  { name: 'Google Ads', value: 200 },
];

// Recent Activity
export const recentActivity: Activity[] = [
  { id: 1, user: "Anna Wintour", action: "Liked your post", time: "2m ago" },
  { id: 2, user: "Vogue Magazine", action: "Mentioned you in a story", time: "15m ago" },
  { id: 3, user: "Campaign #SummerVibes", action: "Reached 100k views", time: "1h ago" },
  { id: 4, user: "New Collection", action: "Launched successfully", time: "3h ago" },
];

// Campaigns
export const campaigns: Campaign[] = [
  { id: 1, name: 'Summer Vibes 2024', status: 'Active', reach: '1.2M', conversion: '3.4%' },
  { id: 2, name: 'Winter Collection Teaser', status: 'Scheduled', reach: '-', conversion: '-' },
  { id: 3, name: 'Black Friday Sale', status: 'Completed', reach: '5.5M', conversion: '8.1%' },
  { id: 4, name: 'Influencer Collab', status: 'Active', reach: '800k', conversion: '4.2%' },
];

// Notifications
export const notifications: Notification[] = [
  { id: 1, message: 'New order received from London', time: '2 min ago', read: false },
  { id: 2, message: 'Campaign "Summer Vibes" reached 1M views', time: '15 min ago', read: false },
  { id: 3, message: 'New follower: Vogue Magazine', time: '1 hour ago', read: false },
  { id: 4, message: 'Weekly report is ready', time: '3 hours ago', read: true },
];
