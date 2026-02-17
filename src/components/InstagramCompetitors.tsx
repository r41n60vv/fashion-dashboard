'use client';

import { useState, useEffect, useMemo } from 'react';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import CardMedia from '@mui/material/CardMedia';
import Typography from '@mui/material/Typography';
import Grid from '@mui/material/Grid';
import Box from '@mui/material/Box';
import Slider from '@mui/material/Slider';
import FormControl from '@mui/material/FormControl';
import InputLabel from '@mui/material/InputLabel';
import Select from '@mui/material/Select';
import MenuItem from '@mui/material/MenuItem';
import Chip from '@mui/material/Chip';
import Tabs from '@mui/material/Tabs';
import Tab from '@mui/material/Tab';
import Alert from '@mui/material/Alert';
import CircularProgress from '@mui/material/CircularProgress';
import Avatar from '@mui/material/Avatar';
import FavoriteIcon from '@mui/icons-material/Favorite';
import ChatBubbleIcon from '@mui/icons-material/ChatBubble';

import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface CompetitorPost {
  post_id: string;
  shortcode: string | null;
  caption: string | null;
  likes: number;
  comments: number;
  media_type: string | null;
  posted_at: string | null;
  media_url: string | null;
  permalink: string | null;
  scraped_at: string;
}

interface CompetitorAnalytics {
  totalLikes: number;
  totalComments: number;
  avgLikes: number;
  avgComments: number;
  engagementRate: string;
  postsCount: number;
}

interface Competitor {
  username: string;
  full_name: string | null;
  biography: string | null;
  profile_pic_url: string | null;
  is_private: number;
  followers: number;
  following: number;
  posts_count: number;
  last_updated: string;
  posts: CompetitorPost[];
  history: {
    scraped_at: string;
    followers: number;
    following: number;
    posts_count: number;
  }[];
  analytics: CompetitorAnalytics;
}

interface ScrapedData {
  success: boolean;
  data: Competitor[];
  scrapedAt: string;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;
  return (
    <div role="tabpanel" hidden={value !== index} {...other}>
      {value === index && <Box sx={{ py: 3 }}>{children}</Box>}
    </div>
  );
}

export default function InstagramCompetitors() {
  const [competitors, setCompetitors] = useState<Competitor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tabValue, setTabValue] = useState(0);
  const [selectedCompetitor, setSelectedCompetitor] = useState<string>('all');
  
  // Filters
  const [filters, setFilters] = useState({
    minLikes: 0,
    maxLikes: 100000,
    minComments: 0,
    maxComments: 5000,
    mediaType: 'all',
    sortBy: 'date'
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetch('/api/scraped-instagram');
      const data: ScrapedData = await response.json();
      
      if (!data.success) {
        throw new Error('Failed to fetch data');
      }
      
      setCompetitors(data.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  // Get all posts from all competitors
  const allPosts = useMemo(() => {
    const posts: (CompetitorPost & { username: string })[] = [];
    
    competitors.forEach(comp => {
      comp.posts.forEach(post => {
        posts.push({ ...post, username: comp.username });
      });
    });
    
    return posts;
  }, [competitors]);

  // Filter posts
  const filteredPosts = useMemo(() => {
    let result = [...allPosts];
    
    // Filter by competitor
    if (selectedCompetitor !== 'all') {
      result = result.filter(post => post.username === selectedCompetitor);
    }
    
    // Apply range filters
    result = result.filter(post => 
      post.likes >= filters.minLikes && 
      post.likes <= filters.maxLikes &&
      post.comments >= filters.minComments && 
      post.comments <= filters.maxComments
    );
    
    // Apply media type filter
    if (filters.mediaType !== 'all') {
      result = result.filter(post => post.media_type === filters.mediaType);
    }
    
    // Apply sorting
    switch (filters.sortBy) {
      case 'likes':
        result.sort((a, b) => b.likes - a.likes);
        break;
      case 'comments':
        result.sort((a, b) => b.comments - a.comments);
        break;
      case 'engagement':
        result.sort((a, b) => (b.likes + b.comments) - (a.likes + a.comments));
        break;
      case 'date':
      default:
        result.sort((a, b) => {
          const dateA = a.posted_at ? new Date(a.posted_at).getTime() : 0;
          const dateB = b.posted_at ? new Date(b.posted_at).getTime() : 0;
          return dateB - dateA;
        });
    }
    
    return result;
  }, [allPosts, selectedCompetitor, filters]);

  const formatNumber = (num: number) => {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight={400}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        {error}. <button onClick={fetchData}>Retry</button>
      </Alert>
    );
  }

  if (competitors.length === 0) {
    return (
      <Alert severity="info">
        No data available yet. Data will be collected by GitHub Actions every hour.
      </Alert>
    );
  }

  return (
    <Box>
      {/* Competitor Overview Cards */}
      <Typography variant="h5" gutterBottom>Competitor Overview</Typography>
      <Grid container spacing={3} sx={{ mb: 4 }}>
        {competitors.map((comp) => (
          <Grid size={{ xs: 12, md: 6, lg: 3 }} key={comp.username}>
            <Card>
              <CardContent>
                <Box display="flex" alignItems="center" gap={2} mb={2}>
                  <Avatar src={comp.profile_pic_url || undefined} sx={{ width: 50, height: 50 }}>
                    {comp.username[0].toUpperCase()}
                  </Avatar>
                  <Box>
                    <Typography variant="h6">@{comp.username}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {formatNumber(comp.followers)} followers
                    </Typography>
                  </Box>
                </Box>
                
                <Box display="flex" justifyContent="space-around">
                  <Box textAlign="center">
                    <Typography variant="h6" color="primary">
                      {formatNumber(comp.analytics.avgLikes)}
                    </Typography>
                    <Typography variant="caption">Avg Likes</Typography>
                  </Box>
                  <Box textAlign="center">
                    <Typography variant="h6" color="primary">
                      {comp.analytics.engagementRate}%
                    </Typography>
                    <Typography variant="caption">Engagement</Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Tabs for different views */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)}>
          <Tab label="Posts Feed" />
          <Tab label="Analytics" />
          <Tab label="Growth Charts" />
        </Tabs>
      </Box>

      {/* Posts Feed Tab */}
      <TabPanel value={tabValue} index={0}>
        {/* Filters */}
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>Filters</Typography>
            <Grid container spacing={3}>
              <Grid size={{ xs: 12, md: 3 }}>
                <FormControl fullWidth>
                  <InputLabel>Competitor</InputLabel>
                  <Select
                    value={selectedCompetitor}
                    onChange={(e) => setSelectedCompetitor(e.target.value)}
                  >
                    <MenuItem value="all">All Competitors</MenuItem>
                    {competitors.map(c => (
                      <MenuItem key={c.username} value={c.username}>@{c.username}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>

              <Grid size={{ xs: 12, md: 3 }}>
                <Typography variant="body2">Likes: {formatNumber(filters.minLikes)} - {formatNumber(filters.maxLikes)}</Typography>
                <Slider
                  value={[filters.minLikes, filters.maxLikes]}
                  onChange={(_, v) => setFilters({...filters, minLikes: v[0], maxLikes: v[1]})}
                  max={100000}
                  step={1000}
                />
              </Grid>

              <Grid size={{ xs: 12, md: 3 }}>
                <Typography variant="body2">Comments: {filters.minComments} - {filters.maxComments}</Typography>
                <Slider
                  value={[filters.minComments, filters.maxComments]}
                  onChange={(_, v) => setFilters({...filters, minComments: v[0], maxComments: v[1]})}
                  max={5000}
                  step={100}
                />
              </Grid>

              <Grid size={{ xs: 12, md: 3 }}>
                <FormControl fullWidth>
                  <InputLabel>Sort By</InputLabel>
                  <Select
                    value={filters.sortBy}
                    onChange={(e) => setFilters({...filters, sortBy: e.target.value})}
                  >
                    <MenuItem value="date">Date</MenuItem>
                    <MenuItem value="likes">Likes</MenuItem>
                    <MenuItem value="comments">Comments</MenuItem>
                    <MenuItem value="engagement">Total Engagement</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
            </Grid>
          </CardContent>
        </Card>

        <Typography variant="subtitle1" gutterBottom>
          Showing {filteredPosts.length} posts
        </Typography>

        <Grid container spacing={3}>
          {filteredPosts.map((post) => (
            <Grid size={{ xs: 12, md: 6, lg: 4 }} key={`${post.username}-${post.post_id}`}>
              <Card>
                <CardMedia
                  component="div"
                  sx={{ height: 300, backgroundColor: 'grey.300' }}
                />
                <CardContent>
                  <Box display="flex" alignItems="center" gap={1} mb={1}>
                    <Typography variant="subtitle2" fontWeight="bold">@{post.username}</Typography>
                    <Chip 
                      label={post.media_type || 'image'} 
                      size="small" 
                      sx={{ ml: 'auto' }}
                    />
                  </Box>
                  
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    {post.caption ? (post.caption.length > 100 ? post.caption.slice(0, 100) + '...' : post.caption) : 'No caption'}
                  </Typography>

                  <Box display="flex" gap={2}>
                    <Box display="flex" alignItems="center" gap={0.5}>
                      <FavoriteIcon fontSize="small" color="error" />
                      <Typography variant="caption">{formatNumber(post.likes)}</Typography>
                    </Box>
                    <Box display="flex" alignItems="center" gap={0.5}>
                      <ChatBubbleIcon fontSize="small" />
                      <Typography variant="caption">{formatNumber(post.comments)}</Typography>
                    </Box>
                  </Box>

                  <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                    {post.posted_at ? new Date(post.posted_at).toLocaleDateString() : 'Unknown date'}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      </TabPanel>

      {/* Analytics Tab */}
      <TabPanel value={tabValue} index={1}>
        <Grid container spacing={3}>
          {competitors.map((comp) => (
            <Grid size={{ xs: 12, md: 6 }} key={comp.username}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>@{comp.username} Analytics</Typography>
                  <Box display="grid" gridTemplateColumns="1fr 1fr" gap={2}>
                    <Box>
                      <Typography variant="caption" color="text.secondary">Total Likes (last 24 posts)</Typography>
                      <Typography variant="h5">{formatNumber(comp.analytics.totalLikes)}</Typography>
                    </Box>
                    <Box>
                      <Typography variant="caption" color="text.secondary">Total Comments</Typography>
                      <Typography variant="h5">{formatNumber(comp.analytics.totalComments)}</Typography>
                    </Box>
                    <Box>
                      <Typography variant="caption" color="text.secondary">Avg Likes per Post</Typography>
                      <Typography variant="h5">{formatNumber(comp.analytics.avgLikes)}</Typography>
                    </Box>
                    <Box>
                      <Typography variant="caption" color="text.secondary">Engagement Rate</Typography>
                      <Typography variant="h5" color="primary">{comp.analytics.engagementRate}%</Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      </TabPanel>

      {/* Growth Charts Tab */}
      <TabPanel value={tabValue} index={2}>
        {competitors.map((comp) => (
          comp.history.length > 1 && (
            <Card key={comp.username} sx={{ mb: 3 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>@{comp.username} - Follower Growth</Typography>
                <Box height={300}>
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={comp.history}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis 
                        dataKey="scraped_at" 
                        tickFormatter={(value) => new Date(value).toLocaleDateString()}
                      />
                      <YAxis tickFormatter={(value) => formatNumber(value)} />
                      <Tooltip 
                        labelFormatter={(value) => new Date(value as string).toLocaleString()}
                      />
                      <Legend />
                      <Line 
                        type="monotone" 
                        dataKey="followers" 
                        stroke="#8884d8" 
                        name="Followers"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </Box>
              </CardContent>
            </Card>
          )
        ))}
      </TabPanel>
    </Box>
  );
}
