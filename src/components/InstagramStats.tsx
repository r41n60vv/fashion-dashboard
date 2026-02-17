'use client';

import { useState, useEffect } from 'react';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Typography from '@mui/material/Typography';
import Grid from '@mui/material/Grid';
import Box from '@mui/material/Box';
import Avatar from '@mui/material/Avatar';
import CircularProgress from '@mui/material/CircularProgress';
import Alert from '@mui/material/Alert';
import ImageList from '@mui/material/ImageList';
import ImageListItem from '@mui/material/ImageListItem';
import ImageListItemBar from '@mui/material/ImageListItemBar';
import IconButton from '@mui/material/IconButton';
import FavoriteIcon from '@mui/icons-material/Favorite';
import ChatBubbleIcon from '@mui/icons-material/ChatBubble';

interface InstagramProfile {
  id: string;
  username: string;
  name: string;
  profile_picture_url: string;
  followers_count: number;
  follows_count: number;
  media_count: number;
}

interface InstagramMedia {
  id: string;
  caption: string;
  media_type: 'IMAGE' | 'VIDEO' | 'CAROUSEL_ALBUM';
  media_url: string;
  thumbnail_url?: string;
  permalink: string;
  timestamp: string;
  like_count: number;
  comments_count: number;
}

export default function InstagramStats() {
  const [profile, setProfile] = useState<InstagramProfile | null>(null);
  const [media, setMedia] = useState<InstagramMedia[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchInstagramData();
  }, []);

  const fetchInstagramData = async () => {
    try {
      setLoading(true);
      setError(null);

      // Fetch profile
      const profileRes = await fetch('/api/instagram?endpoint=profile');
      if (!profileRes.ok) throw new Error('Failed to fetch profile');
      const profileData = await profileRes.json();
      setProfile(profileData);

      // Fetch media
      const mediaRes = await fetch('/api/instagram?endpoint=media&limit=6');
      if (!mediaRes.ok) throw new Error('Failed to fetch media');
      const mediaData = await mediaRes.json();
      setMedia(mediaData.data || []);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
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
        {error}. Make sure you have configured INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID in .env.local
      </Alert>
    );
  }

  const engagementRate = profile 
    ? ((media.reduce((acc, m) => acc + m.like_count + m.comments_count, 0) / media.length) / profile.followers_count * 100).toFixed(2)
    : '0';

  return (
    <Box>
      {profile && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Grid container spacing={3} alignItems="center">
              <Grid size={{ xs: 12, md: 2 }}>
                <Avatar
                  src={profile.profile_picture_url}
                  sx={{ width: 100, height: 100 }}
                />
              </Grid>
              <Grid size={{ xs: 12, md: 10 }}>
                <Typography variant="h5" gutterBottom>
                  @{profile.username}
                </Typography>
                <Typography variant="body1" color="text.secondary" gutterBottom>
                  {profile.name}
                </Typography>
                <Box display="flex" gap={4} mt={2}>
                  <Box textAlign="center">
                    <Typography variant="h6">{profile.media_count.toLocaleString()}</Typography>
                    <Typography variant="body2" color="text.secondary">Posts</Typography>
                  </Box>
                  <Box textAlign="center">
                    <Typography variant="h6">{profile.followers_count.toLocaleString()}</Typography>
                    <Typography variant="body2" color="text.secondary">Followers</Typography>
                  </Box>
                  <Box textAlign="center">
                    <Typography variant="h6">{profile.follows_count.toLocaleString()}</Typography>
                    <Typography variant="body2" color="text.secondary">Following</Typography>
                  </Box>
                  <Box textAlign="center">
                    <Typography variant="h6">{engagementRate}%</Typography>
                    <Typography variant="body2" color="text.secondary">Engagement</Typography>
                  </Box>
                </Box>
              </Grid>
            </Grid>
          </CardContent>
        </Card>
      )}

      <Typography variant="h6" gutterBottom>
        Recent Posts
      </Typography>

      <ImageList cols={3} gap={16}>
        {media.map((item) => (
          <ImageListItem key={item.id}>
            <img
              src={item.media_type === 'VIDEO' ? item.thumbnail_url : item.media_url}
              alt={item.caption?.slice(0, 50) || 'Instagram post'}
              loading="lazy"
              style={{ borderRadius: 8 }}
            />
            <ImageListItemBar
              title={
                <Box display="flex" alignItems="center" gap={1}>
                  <FavoriteIcon fontSize="small" />
                  <Typography variant="caption">{item.like_count.toLocaleString()}</Typography>
                  <ChatBubbleIcon fontSize="small" />
                  <Typography variant="caption">{item.comments_count.toLocaleString()}</Typography>
                </Box>
              }
              subtitle={new Date(item.timestamp).toLocaleDateString()}
              actionIcon={
                <IconButton
                  sx={{ color: 'rgba(255, 255, 255, 0.54)' }}
                  onClick={() => window.open(item.permalink, '_blank')}
                >
                  <Typography variant="caption">View</Typography>
                </IconButton>
              }
            />
          </ImageListItem>
        ))}
      </ImageList>
    </Box>
  );
}
