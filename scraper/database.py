import sqlite3
import os
from datetime import datetime


def init_database(db_path="instagram_data.db"):
    """Initialize SQLite database with required tables"""

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Competitors table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT,
            biography TEXT,
            profile_pic_url TEXT,
            is_private BOOLEAN DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Posts history table - stores every scraping
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            post_id TEXT NOT NULL,
            shortcode TEXT,
            caption TEXT,
            likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            media_type TEXT,
            posted_at DATETIME,
            scraped_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            media_url TEXT,
            permalink TEXT,
            UNIQUE(username, post_id, scraped_at)
        )
    """)

    # Snapshots table - tracks follower/following counts over time
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            followers INTEGER DEFAULT 0,
            following INTEGER DEFAULT 0,
            posts_count INTEGER DEFAULT 0,
            scraped_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Indexes for better performance
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_posts_username ON posts_history(username)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_posts_posted_at ON posts_history(posted_at)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_snapshots_username ON snapshots(username)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_snapshots_date ON snapshots(scraped_at)"
    )

    conn.commit()
    conn.close()
    print(f"Database initialized at {db_path}")


def insert_competitor(
    db_path, username, full_name=None, biography=None, profile_pic_url=None
):
    """Insert or update competitor info"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT OR REPLACE INTO competitors (username, full_name, biography, profile_pic_url, updated_at)
        VALUES (?, ?, ?, ?, ?)
    """,
        (username, full_name, biography, profile_pic_url, datetime.now()),
    )

    conn.commit()
    conn.close()


def insert_post(db_path, username, post_data):
    """Insert post data into history"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO posts_history 
        (username, post_id, shortcode, caption, likes, comments, media_type, posted_at, media_url, permalink)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            username,
            post_data.get("id"),
            post_data.get("shortcode"),
            post_data.get("caption", ""),
            post_data.get("likes", 0),
            post_data.get("comments", 0),
            post_data.get("media_type", "image"),
            post_data.get("posted_at"),
            post_data.get("media_url"),
            post_data.get("permalink"),
        ),
    )

    conn.commit()
    conn.close()


def insert_snapshot(db_path, username, followers, following, posts_count):
    """Insert profile snapshot"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO snapshots (username, followers, following, posts_count)
        VALUES (?, ?, ?, ?)
    """,
        (username, followers, following, posts_count),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    # Initialize database
    db_path = os.path.join(os.path.dirname(__file__), "instagram_data.db")
    init_database(db_path)

    # Add competitors
    competitors = ["magdabutrym", "nourhammour_paris", "rixo", "roksandailincic"]

    for username in competitors:
        insert_competitor(db_path, username)
        print(f"Added competitor: {username}")

    print("Database setup complete!")
