import { NextResponse } from 'next/server';
import { open } from 'sqlite';
import sqlite3 from 'sqlite3';
import path from 'path';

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
}

interface Post {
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

interface HistoryPoint {
  scraped_at: string;
  followers: number;
  following: number;
  posts_count: number;
}

export async function GET(_request: Request) {
  try {
    // Open SQLite database
    const dbPath = path.join(process.cwd(), 'public', 'data', 'instagram_data.db');
    
    const db = await open({
      filename: dbPath,
      driver: sqlite3.Database
    });

    // Get all competitors with their latest snapshot
    const competitors = await db.all<Competitor[]>(`
      SELECT 
        c.username,
        c.full_name,
        c.biography,
        c.profile_pic_url,
        c.is_private,
        s.followers,
        s.following,
        s.posts_count,
        s.scraped_at as last_updated
      FROM competitors c
      LEFT JOIN snapshots s ON c.username = s.username
      WHERE s.scraped_at = (
        SELECT MAX(scraped_at) 
        FROM snapshots 
        WHERE username = c.username
      )
      ORDER BY c.username
    `);

    // Get posts for each competitor (last 24)
    const competitorsWithPosts = await Promise.all(
      competitors.map(async (competitor: Competitor) => {
        const posts = await db.all<Post[]>(`
          SELECT 
            post_id,
            shortcode,
            caption,
            likes,
            comments,
            media_type,
            posted_at,
            media_url,
            permalink,
            scraped_at
          FROM posts_history
          WHERE username = ?
          ORDER BY posted_at DESC
          LIMIT 24
        `, [competitor.username]);

        // Get historical data for analytics
        const history = await db.all<HistoryPoint[]>(`
          SELECT 
            scraped_at,
            followers,
            following,
            posts_count
          FROM snapshots
          WHERE username = ?
          ORDER BY scraped_at ASC
        `, [competitor.username]);

        // Calculate engagement metrics
        const totalLikes = posts.reduce((sum: number, post: Post) => sum + (post.likes || 0), 0);
        const totalComments = posts.reduce((sum: number, post: Post) => sum + (post.comments || 0), 0);
        const avgLikes = posts.length > 0 ? totalLikes / posts.length : 0;
        const avgComments = posts.length > 0 ? totalComments / posts.length : 0;
        const engagementRate = competitor.followers > 0 
          ? ((totalLikes + totalComments) / posts.length / competitor.followers * 100).toFixed(2)
          : '0';

        return {
          ...competitor,
          posts,
          history,
          analytics: {
            totalLikes,
            totalComments,
            avgLikes: Math.round(avgLikes),
            avgComments: Math.round(avgComments),
            engagementRate,
            postsCount: posts.length
          }
        };
      })
    );

    await db.close();

    return NextResponse.json({
      success: true,
      data: competitorsWithPosts,
      scrapedAt: new Date().toISOString()
    });

  } catch (error) {
    console.error('Database error:', error);
    return NextResponse.json(
      { 
        success: false, 
        error: 'Failed to fetch Instagram data',
        details: error instanceof Error ? error.message : 'Unknown error'
      },
      { status: 500 }
    );
  }
}
