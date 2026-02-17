import requests
import json
import re
import os
import time
from datetime import datetime
from database import init_database, insert_post, insert_snapshot, insert_competitor

# List of competitors to scrape
COMPETITORS = ["magdabutrym", "nourhammour_paris", "rixo", "roksandailincic"]

# Headers to mimic real browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}


def scrape_profile_requests(username):
    """Scrape profile using HTTP requests"""
    print(f"\n{'=' * 60}")
    print(f"Scraping profile: {username}")
    print(f"{'=' * 60}")

    url = f"https://www.instagram.com/{username}/"

    try:
        # Make request
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()

        content = response.text

        # Check if page not found
        if "Sorry, this page isn't available" in content:
            print(f"❌ Profile {username} not found")
            return None

        # Check if private
        is_private = "This Account is Private" in content

        profile_data = {"username": username, "is_private": is_private, "posts": []}

        if is_private:
            print(f"🔒 Profile {username} is private, skipping posts")
            return profile_data

        # Extract meta description
        meta_match = re.search(
            r'<meta[^>]*property="og:description"[^>]*content="([^"]*)"', content
        )
        if meta_match:
            meta_desc = meta_match.group(1)
            print(f"Meta description: {meta_desc[:100]}...")

            # Parse counts
            followers_match = re.search(r"([\d,.]+[KkMm]?)\s*Followers", meta_desc)
            following_match = re.search(r"([\d,.]+[KkMm]?)\s*Following", meta_desc)
            posts_match = re.search(r"([\d,.]+[KkMm]?)\s*Posts", meta_desc)

            profile_data["followers"] = (
                parse_count(followers_match.group(1)) if followers_match else 0
            )
            profile_data["following"] = (
                parse_count(following_match.group(1)) if following_match else 0
            )
            profile_data["posts_count"] = (
                parse_count(posts_match.group(1)) if posts_match else 0
            )

            print(f"📊 Followers: {profile_data['followers']:,}")
            print(f"📊 Following: {profile_data['following']:,}")
            print(f"📊 Posts: {profile_data['posts_count']:,}")

        # Try to extract sharedData
        shared_data_match = re.search(
            r"window\._sharedData\s*=\s*({.+?});</script>", content
        )
        if shared_data_match:
            try:
                shared_data = json.loads(shared_data_match.group(1))
                user_data = (
                    shared_data.get("entry_data", {})
                    .get("ProfilePage", [{}])[0]
                    .get("graphql", {})
                    .get("user", {})
                )

                # Get posts
                edges = user_data.get("edge_owner_to_timeline_media", {}).get(
                    "edges", []
                )

                for edge in edges[:24]:
                    node = edge.get("node", {})

                    post = {
                        "id": node.get("id"),
                        "shortcode": node.get("shortcode"),
                        "caption": extract_caption(node),
                        "likes": node.get("edge_liked_by", {}).get("count", 0),
                        "comments": node.get("edge_media_to_comment", {}).get(
                            "count", 0
                        ),
                        "media_type": "video" if node.get("is_video") else "image",
                        "posted_at": datetime.fromtimestamp(
                            node.get("taken_at_timestamp", 0)
                        ).isoformat(),
                        "media_url": node.get("display_url"),
                        "permalink": f"https://instagram.com/p/{node.get('shortcode')}/",
                    }

                    profile_data["posts"].append(post)
                    print(
                        f"  📷 Post: {post['likes']:,} likes, {post['comments']:,} comments"
                    )

                print(f"✅ Found {len(profile_data['posts'])} posts")

            except json.JSONDecodeError as e:
                print(f"  ⚠️ Could not parse JSON: {e}")
        else:
            print("  ⚠️ No sharedData found")

        return profile_data

    except requests.RequestException as e:
        print(f"❌ Request error for {username}: {e}")
        return None
    except Exception as e:
        print(f"❌ Error scraping {username}: {e}")
        return None


def extract_caption(node):
    """Extract caption text from post node"""
    try:
        edges = node.get("edge_media_to_caption", {}).get("edges", [])
        if edges:
            return edges[0].get("node", {}).get("text", "")
    except:
        pass
    return ""


def parse_count(count_str):
    """Parse count string like '235K' to number"""
    if not count_str:
        return 0

    count_str = count_str.replace(",", "").strip()

    if count_str.endswith("K") or count_str.endswith("k"):
        return int(float(count_str[:-1]) * 1000)
    elif count_str.endswith("M") or count_str.endswith("m"):
        return int(float(count_str[:-1]) * 1000000)
    else:
        try:
            return int(count_str)
        except:
            return 0


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print("Instagram Scraper Started (HTTP Version)")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Initialize database
    db_path = os.path.join(os.path.dirname(__file__), "instagram_data.db")
    init_database(db_path)

    results = {"success": [], "failed": [], "total_posts": 0}

    for username in COMPETITORS:
        profile_data = scrape_profile_requests(username)

        if profile_data:
            # Save to database
            insert_competitor(
                db_path,
                username,
                profile_data.get("full_name"),
                profile_data.get("biography"),
                profile_data.get("profile_pic_url"),
            )

            insert_snapshot(
                db_path,
                username,
                profile_data.get("followers", 0),
                profile_data.get("following", 0),
                profile_data.get("posts_count", 0),
            )

            for post in profile_data.get("posts", []):
                insert_post(db_path, username, post)

            results["success"].append(username)
            results["total_posts"] += len(profile_data.get("posts", []))
        else:
            results["failed"].append(username)

        # Delay between requests
        if username != COMPETITORS[-1]:
            delay = 30
            print(f"\n⏳ Waiting {delay} seconds before next profile...")
            time.sleep(delay)

    # Save summary
    summary = {
        "timestamp": datetime.now().isoformat(),
        "success": results["success"],
        "failed": results["failed"],
        "total_posts": results["total_posts"],
    }

    summary_path = os.path.join(os.path.dirname(__file__), "last_scrape_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 60)
    print("Scraping Complete!")
    print(f"✅ Successful: {len(results['success'])}")
    print(f"❌ Failed: {len(results['failed'])}")
    print(f"📊 Total posts collected: {results['total_posts']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
