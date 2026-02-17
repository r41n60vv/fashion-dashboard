import { NextResponse } from 'next/server';

const INSTAGRAM_API_BASE = 'https://graph.facebook.com/v18.0';

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const endpoint = searchParams.get('endpoint');
  
  const accessToken = process.env.INSTAGRAM_ACCESS_TOKEN;
  const accountId = process.env.INSTAGRAM_ACCOUNT_ID;

  if (!accessToken || !accountId) {
    return NextResponse.json(
      { error: 'Missing Instagram API credentials' },
      { status: 500 }
    );
  }

  try {
    let url: string;

    switch (endpoint) {
      case 'profile':
        // Get account info
        url = `${INSTAGRAM_API_BASE}/${accountId}?fields=id,username,name,profile_picture_url,followers_count,follows_count,media_count&access_token=${accessToken}`;
        break;
      
      case 'media':
        // Get recent media
        const limit = searchParams.get('limit') || '10';
        url = `${INSTAGRAM_API_BASE}/${accountId}/media?fields=id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count&limit=${limit}&access_token=${accessToken}`;
        break;
      
      case 'insights':
        // Get account insights
        const metric = searchParams.get('metric') || 'follower_count';
        const period = searchParams.get('period') || 'day';
        url = `${INSTAGRAM_API_BASE}/${accountId}/insights?metric=${metric}&period=${period}&access_token=${accessToken}`;
        break;
      
      default:
        return NextResponse.json(
          { error: 'Invalid endpoint' },
          { status: 400 }
        );
    }

    const response = await fetch(url);
    
    if (!response.ok) {
      const errorData = await response.json();
      return NextResponse.json(
        { error: errorData.error?.message || 'Instagram API error' },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);

  } catch {
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
