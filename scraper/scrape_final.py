import asyncio
import json
import random
import re
from datetime import datetime
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from database import init_database, insert_post, insert_snapshot, insert_competitor
import os

# List of competitors to scrape
COMPETITORS = ["magdabutrym", "nourhammour_paris", "rixo", "roksandailincic"]

# More realistic delays
MIN_DELAY = 2
MAX_DELAY = 5


def random_delay():
    """Generate random delay"""
    return random.uniform(MIN_DELAY, MAX_DELAY)


async def scrape_instagram_profile(page, username):
    """Scrape Instagram profile data with better stealth"""
    print(f"\n{'=' * 60}")
    print(f"Scraping profile: {username}")
    print(f"{'=' * 60}")

    url = f"https://www.instagram.com/{username}/"

    try:
        # Navigate with stealth
        print("  🌐 Loading page...")
        response = await page.goto(url, wait_until="networkidle", timeout=90000)

        if not response:
            print(f"  ❌ No response from {url}")
            return None

        print(f"  ✅ Page loaded (status: {response.status})")

        # Wait for initial render
        await asyncio.sleep(random_delay() + 3)

        # Check for login wall or blocks
        page_title = await page.title()
        print(f"  📄 Page title: {page_title}")

        # Check if we got a valid page
        content_sample = await page.content()
        if len(content_sample) < 5000:
            print(
                f"  ⚠️ Page content too short ({len(content_sample)} chars), might be blocked"
            )
            # Try to get more info
            body_text = await page.inner_text("body")
            print(f"  📝 Body text preview: {body_text[:200]}")

        # Check if profile exists
        try:
            not_found = await page.query_selector("text=/page.*not.*available/i")
            if not_found:
                print(f"  ❌ Profile not found")
                return None
        except:
            pass

        # Extract meta description
        try:
            meta_desc = await page.get_attribute(
                'meta[property="og:description"]', "content"
            )
            if meta_desc:
                print(f"  📋 Meta: {meta_desc[:100]}...")

                # Parse counts
                followers_match = re.search(r"([\d,.]+[KkMm]?)\s*Followers", meta_desc)
                following_match = re.search(r"([\d,.]+[KkMm]?)\s*Following", meta_desc)
                posts_match = re.search(r"([\d,.]+[KkMm]?)\s*Posts", meta_desc)

                profile_data = {"username": username, "is_private": False, "posts": []}

                if followers_match:
                    profile_data["followers"] = parse_count(followers_match.group(1))
                    print(f"  👥 Followers: {profile_data['followers']:,}")
                if following_match:
                    profile_data["following"] = parse_count(following_match.group(1))
                    print(f"  👤 Following: {profile_data['following']:,}")
                if posts_match:
                    profile_data["posts_count"] = parse_count(posts_match.group(1))
                    print(f"  📊 Posts: {profile_data['posts_count']:,}")
        except Exception as e:
            print(f"  ⚠️ Could not extract meta: {e}")
            profile_data = {"username": username, "is_private": False, "posts": []}

        # Try to extract posts
        posts = await extract_posts(page)
        profile_data["posts"] = posts[:24]

        print(f"  ✅ Found {len(profile_data['posts'])} posts")
        return profile_data

    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        import traceback

        traceback.print_exc()
        return None


async def extract_posts(page):
    """Extract posts with multiple methods"""
    posts = []

    try:
        # Method 1: Try to get data from page's JavaScript variables
        print("  🔍 Trying JavaScript extraction...")

        # Wait for posts to appear
        try:
            await page.wait_for_selector("article", timeout=10000)
            print("  ✅ Article element found")
        except:
            print("  ⚠️ Article element not found, continuing...")

        # Try to find and extract post data
        js_result = await page.evaluate("""() => {
            // Try multiple data sources
            const data = [];
            
            // Method 1: Look for _sharedData
            if (window._sharedData) {
                try {
                    const user = window._sharedData.entry_data?.ProfilePage?.[0]?.graphql?.user;
                    if (user && user.edge_owner_to_timeline_media) {
                        return {
                            source: '_sharedData',
                            edges: user.edge_owner_to_timeline_media.edges
                        };
                    }
                } catch (e) {}
            }
            
            // Method 2: Look for __additionalDataLoaded
            if (window.__additionalDataLoaded) {
                for (let key in window.__additionalDataLoaded) {
                    try {
                        const user = window.__additionalDataLoaded[key]?.graphql?.user;
                        if (user && user.edge_owner_to_timeline_media) {
                            return {
                                source: '__additionalDataLoaded',
                                edges: user.edge_owner_to_timeline_media.edges
                            };
                        }
                    } catch (e) {}
                }
            }
            
            // Method 3: Look for any data in window
            for (let key in window) {
                try {
                    const val = window[key];
                    if (val && typeof val === 'object') {
                        if (val.graphql?.user?.edge_owner_to_timeline_media) {
                            return {
                                source: 'window.' + key,
                                edges: val.graphql.user.edge_owner_to_timeline_media.edges
                            };
                        }
                    }
                } catch (e) {}
            }
            
            return {source: 'none', edges: []};
        }""")

        if js_result and js_result.get("edges"):
            print(
                f"  ✅ Found {len(js_result['edges'])} posts via {js_result['source']}"
            )

            for edge in js_result["edges"][:24]:
                node = edge.get("node", {})
                post = {
                    "id": node.get("id", f"post_{len(posts)}"),
                    "shortcode": node.get("shortcode"),
                    "caption": extract_caption(node),
                    "likes": node.get("edge_liked_by", {}).get("count", 0),
                    "comments": node.get("edge_media_to_comment", {}).get("count", 0),
                    "media_type": "video" if node.get("is_video") else "image",
                    "posted_at": datetime.fromtimestamp(
                        node.get("taken_at_timestamp", 0)
                    ).isoformat()
                    if node.get("taken_at_timestamp")
                    else None,
                    "media_url": node.get("display_url"),
                    "permalink": f"https://instagram.com/p/{node.get('shortcode')}/"
                    if node.get("shortcode")
                    else None,
                }
                posts.append(post)
                print(f"    📷 {post['likes']:,} likes, {post['comments']:,} comments")

        # Method 2: If no posts from JS, try to find links
        if not posts:
            print("  🔍 Trying link extraction...")
            links = await page.query_selector_all('article a[href*="/p/"]')
            print(f"  ✅ Found {len(links)} post links")

            for i, link in enumerate(links[:24]):
                try:
                    href = await link.get_attribute("href")
                    if href:
                        shortcode = (
                            href.split("/p/")[1].split("/")[0]
                            if "/p/" in href
                            else None
                        )
                        posts.append(
                            {
                                "id": f"link_{i}",
                                "shortcode": shortcode,
                                "caption": None,
                                "likes": 0,
                                "comments": 0,
                                "media_type": "image",
                                "posted_at": None,
                                "media_url": None,
                                "permalink": f"https://instagram.com{href}"
                                if href.startswith("/")
                                else href,
                            }
                        )
                except Exception as e:
                    print(f"    ⚠️ Error with link {i}: {e}")

        # Scroll to load more
        if len(posts) < 12:
            print("  📜 Scrolling to load more posts...")
            for scroll in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(random_delay() + 2)

                # Try to get more posts after scroll
                new_posts = await extract_posts(page)
                if len(new_posts) > len(posts):
                    posts = new_posts
                    print(f"  ✅ Loaded more posts: {len(posts)}")
                    break

    except Exception as e:
        print(f"  ❌ Error extracting posts: {e}")
        import traceback

        traceback.print_exc()

    return posts


def extract_caption(node):
    """Extract caption from node"""
    try:
        edges = node.get("edge_media_to_caption", {}).get("edges", [])
        if edges:
            return edges[0].get("node", {}).get("text", "")
    except:
        pass
    return ""


def parse_count(count_str):
    """Parse count like '1.2M' or '500K'"""
    if not count_str:
        return 0

    count_str = str(count_str).replace(",", "").strip().upper()

    try:
        if "M" in count_str:
            return int(float(count_str.replace("M", "")) * 1000000)
        elif "K" in count_str:
            return int(float(count_str.replace("K", "")) * 1000)
        else:
            return int(count_str)
    except:
        return 0


async def run_scraper():
    """Main scraper function"""
    print("\n" + "=" * 60)
    print("Instagram Scraper Started")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Initialize database
    db_path = os.path.join(os.path.dirname(__file__), "instagram_data.db")
    init_database(db_path)

    results = {"success": [], "failed": [], "total_posts": 0}

    async with async_playwright() as p:
        # Launch with extensive stealth options
        print("  🚀 Launching browser...")
        browser = await p.chromium.launch(
            headless=True,  # Set to False to see what's happening
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-accelerated-2d-canvas",
                "--disable-gpu",
                "--window-size=1920,1080",
                "--disable-blink-features=AutomationControlled",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
                "--no-first-run",
                "--no-default-browser-check",
            ],
        )

        # Create context with realistic settings
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-US",
            timezone_id="America/New_York",
            geolocation={"latitude": 40.7128, "longitude": -74.0060},
            permissions=["geolocation"],
            color_scheme="light",
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            },
        )

        # Add stealth scripts
        await context.add_init_script("""
            // Hide automation
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
            
            // Fake Chrome
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)

        page = await context.new_page()

        # Apply stealth
        await stealth_async(page)

        # Scrape each competitor
        for i, username in enumerate(COMPETITORS):
            try:
                profile_data = await scrape_instagram_profile(page, username)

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

            except Exception as e:
                print(f"  ❌ Failed: {e}")
                import traceback

                traceback.print_exc()
                results["failed"].append(username)

            # Delay between profiles
            if i < len(COMPETITORS) - 1:
                delay = random.randint(30, 60)
                print(f"\n  ⏳ Waiting {delay}s...")
                await asyncio.sleep(delay)

        await browser.close()

    # Save summary
    summary = {
        "timestamp": datetime.now().isoformat(),
        "success": results["success"],
        "failed": results["failed"],
        "total_posts": results["total_posts"],
    }

    with open("last_scrape_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 60)
    print("Complete!")
    print(f"✅ Success: {len(results['success'])}")
    print(f"❌ Failed: {len(results['failed'])}")
    print(f"📊 Posts: {results['total_posts']}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_scraper())
