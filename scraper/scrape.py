import asyncio
import json
import re
import time
from datetime import datetime
from playwright.async_api import async_playwright
from database import init_database, insert_post, insert_snapshot, insert_competitor
import os

# List of competitors to scrape
COMPETITORS = ["magdabutrym", "nourhammour_paris", "rixo", "roksandailincic"]

# Delay settings (in seconds)
DELAY_BETWEEN_PROFILES = (30, 60)  # Random delay between 30-60 seconds
DELAY_BETWEEN_POSTS = (2, 5)  # Random delay between 2-5 seconds


async def scrape_instagram_profile(page, username):
    """Scrape Instagram profile data"""
    print(f"\n{'=' * 60}")
    print(f"Scraping profile: {username}")
    print(f"{'=' * 60}")

    url = f"https://www.instagram.com/{username}/"

    try:
        # Navigate to profile with longer timeout
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await asyncio.sleep(10)  # Wait for content to load (Instagram is slow)

        # Additional wait for JavaScript to populate data
        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(5)

        # Save screenshot for debugging
        screenshot_path = f"debug_{username}.png"
        await page.screenshot(path=screenshot_path, full_page=True)
        print(f"    📸 Screenshot saved: {screenshot_path}")

        # Check if profile exists
        if await page.query_selector("text=/Sorry, this page isn't available/"):
            print(f"❌ Profile {username} not found")
            return None

        # Check if private
        is_private = bool(await page.query_selector("text=/This Account is Private/"))

        # Extract profile data from meta tags or JSON
        profile_data = {"username": username, "is_private": is_private, "posts": []}

        if is_private:
            print(f"🔒 Profile {username} is private, skipping posts")
            return profile_data

        # Try to extract data from sharedData
        page_content = await page.content()

        # Extract follower/following/post counts from meta description
        meta_match = re.search(
            r'<meta[^>]*description[^>]*content="([^"]*)"', page_content
        )
        if meta_match:
            meta_desc = meta_match.group(1)
            print(f"Meta description: {meta_desc[:100]}...")

            # Parse counts from description like "235K Followers, 1,234 Following, 567 Posts"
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

        # Extract full name and bio
        try:
            # Try to find full name in h2
            full_name_elem = await page.query_selector("h2")
            if full_name_elem:
                profile_data["full_name"] = await full_name_elem.inner_text()

            # Try to find bio
            bio_elem = await page.query_selector('div[class*="-vDIg"]')
            if bio_elem:
                profile_data["biography"] = await bio_elem.inner_text()
        except:
            pass

        # Extract posts from JSON data
        posts_data = await extract_posts_from_page(page)
        profile_data["posts"] = posts_data[:24]  # Last 24 posts

        print(f"✅ Found {len(profile_data['posts'])} posts")

        return profile_data

    except Exception as e:
        print(f"❌ Error scraping {username}: {str(e)}")
        return None


async def extract_posts_from_page(page):
    """Extract post data from Instagram page"""
    posts = []

    try:
        # Wait for posts to load initially
        print("    ⏳ Waiting for posts to load...")
        try:
            await page.wait_for_selector("article a[href*='/p/']", timeout=15000)
            print("    ✅ Posts loaded")
        except:
            print("    ⚠️ Timeout waiting for posts, continuing anyway...")

        # Additional wait for JavaScript to populate data
        await asyncio.sleep(5)

        # Scroll down to load more posts (need more scrolls for 24 posts)
        for i in range(12):
            previous_height = await page.evaluate("document.body.scrollHeight")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(5)  # Wait for content to load

            # Check if new content loaded
            new_height = await page.evaluate("document.body.scrollHeight")
            if new_height == previous_height:
                print(f"    ℹ️ No more content after {i + 1} scrolls")
                break
            else:
                print(f"    📜 Scrolled {i + 1} times, loaded more content")

        # Get page content and extract JSON data
        content = await page.content()

        # Try multiple methods to find data

        # Method 1: window._sharedData (old method)
        shared_data_match = re.search(
            r"window\._sharedData\s*=\s*({.+?});</script>", content
        )

        # Method 2: Look for data in script tags with type="application/json"
        if not shared_data_match:
            json_scripts = re.findall(
                r'<script type="application\/json"[^>]*>({.+?})<\/script>', content
            )
            for script_content in json_scripts:
                try:
                    data = json.loads(script_content)
                    if "graphql" in str(data) or "user" in str(data):

                        class FakeMatch:
                            def group(self, n):
                                return script_content

                        shared_data_match = FakeMatch()
                        break
                except:
                    continue

        # Method 3: Look for any JSON that contains post data patterns
        if not shared_data_match:
            all_scripts = re.findall(
                r"<script[^>]*>(.+?)<\/script>", content, re.DOTALL
            )
            for script in all_scripts:
                if '"shortcode"' in script and '"edge_liked_by"' in script:
                    # Try to extract JSON object
                    json_match = re.search(
                        r'({.+"shortcode".+"edge_liked_by".+})', script, re.DOTALL
                    )
                    if json_match:
                        try:
                            json.loads(json_match.group(1))
                            shared_data_match = json_match
                            break
                        except:
                            continue

        if shared_data_match:
            try:
                shared_data = json.loads(shared_data_match.group(1))
                user_data = (
                    shared_data.get("entry_data", {})
                    .get("ProfilePage", [{}])[0]
                    .get("graphql", {})
                    .get("user", {})
                )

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

                    posts.append(post)
                    print(
                        f"  📷 Post: {post['likes']:,} likes, {post['comments']:,} comments"
                    )

            except json.JSONDecodeError:
                print("  ⚠️ Could not parse JSON data")

        # Method 4: Try to get data via JavaScript execution
        if not posts:
            print("  ⚠️ Trying JavaScript extraction...")
            try:
                js_data = await page.evaluate("""() => {
                    // Try to find data in various global variables
                    if (window._sharedData) {
                        return window._sharedData;
                    }
                    if (window.__initialData) {
                        return window.__initialData;
                    }
                    // Try to find any data structures that look like user data
                    for (let key in window) {
                        if (key.includes('user') || key.includes('profile')) {
                            let data = window[key];
                            if (data && typeof data === 'object' && data.graphql) {
                                return data;
                            }
                        }
                    }
                    return null;
                }""")

                if js_data:
                    user_data = (
                        js_data.get("entry_data", {})
                        .get("ProfilePage", [{}])[0]
                        .get("graphql", {})
                        .get("user", {})
                    )
                    if not user_data:
                        user_data = js_data.get("graphql", {}).get("user", {})

                    if user_data:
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
                                "media_type": "video"
                                if node.get("is_video")
                                else "image",
                                "posted_at": datetime.fromtimestamp(
                                    node.get("taken_at_timestamp", 0)
                                ).isoformat(),
                                "media_url": node.get("display_url"),
                                "permalink": f"https://instagram.com/p/{node.get('shortcode')}/",
                            }
                            posts.append(post)
                            print(
                                f"  📷 Post: {post['likes']:,} likes, {post['comments']:,} comments"
                            )
            except Exception as e:
                print(f"  ⚠️ JavaScript extraction failed: {e}")

        # If no posts found via JSON, try to extract basic info from page structure
        if not posts:
            print("  ⚠️ No posts found via JSON, trying basic extraction...")
            posts = await extract_posts_basic(page)

    except Exception as e:
        print(f"  ❌ Error extracting posts: {str(e)}")

    return posts


async def extract_posts_basic(page):
    """Basic method to extract posts from page structure"""
    posts = []

    try:
        # Try to find post links with their basic info
        # Instagram stores data in various places, let's try to find image links
        post_links = await page.query_selector_all('article a[href*="/p/"]')

        for i, link in enumerate(post_links[:24]):
            try:
                href = await link.get_attribute("href")
                if href:
                    shortcode = (
                        href.split("/p/")[1].split("/")[0] if "/p/" in href else None
                    )

                    post = {
                        "id": f"basic_{i}",
                        "shortcode": shortcode,
                        "caption": None,  # Would need to open post to get this
                        "likes": 0,  # Not available without opening
                        "comments": 0,  # Not available without opening
                        "media_type": "image",
                        "posted_at": None,
                        "media_url": None,
                        "permalink": f"https://instagram.com{href}"
                        if href.startswith("/")
                        else href,
                    }
                    posts.append(post)

            except Exception as e:
                print(f"    ⚠️ Error extracting post {i}: {e}")
                continue

        print(f"  📷 Found {len(posts)} basic post entries")

    except Exception as e:
        print(f"  ❌ Basic extraction failed: {e}")

    return posts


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


def random_delay(delay_range):
    """Generate random delay"""
    import random

    return random.uniform(delay_range[0], delay_range[1])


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
        # Launch browser with advanced stealth options
        browser = await p.chromium.launch(
            headless=True,  # Use True for production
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
            ],
        )

        # Create context with realistic browser fingerprint
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-US",
            timezone_id="America/New_York",
            geolocation={"latitude": 40.7128, "longitude": -74.0060},  # NYC
            permissions=["geolocation"],
            color_scheme="light",
        )

        page = await context.new_page()

        # Add stealth scripts to hide automation
        await page.add_init_script("""
            // Hide webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Hide chrome automation
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Hide permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Override plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
        """)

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
                print(f"❌ Failed to scrape {username}: {e}")
                results["failed"].append(username)

            # Delay between profiles (except last one)
            if i < len(COMPETITORS) - 1:
                delay = random_delay(DELAY_BETWEEN_PROFILES)
                print(f"\n⏳ Waiting {delay:.1f} seconds before next profile...")
                await asyncio.sleep(delay)

        await browser.close()

    # Save results summary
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

    return results


if __name__ == "__main__":
    asyncio.run(run_scraper())
