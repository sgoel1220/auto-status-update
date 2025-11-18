import threading
import time
from datetime import datetime
from utils import (
    load_config, extract_incident_details, get_parsed_feed,
    load_processed_entries, save_processed_entries
)
from enum import Enum, auto

CONFIG_FILE = "config.json"


class FeedType(Enum):
    """Types of monitoring targets."""
    RSS = auto()
    STATIC_PAGE = auto()


class RSSMonitor:
    """Tracks and logs service updates from configured RSS feeds in a daemon thread."""

    def __init__(self, config_file=CONFIG_FILE):
        """Initialize monitor and load configuration/state."""
        self.config = load_config(config_file)
        self.interval = self.config.get("check_interval_seconds", 60) if self.config else 60
        self.processed_entries = load_processed_entries()

        self._initial_run_complete = not self.processed_entries
        self._stop_event = threading.Event()

        print(f"Loaded {len(self.processed_entries)} entries from state file.")

    def _check_feed_updates(self, feed_url, feed_name):
        """Fetches the feed, checks for new entries, and logs updates."""
        try:
            feed = get_parsed_feed(feed_url)
            new_entry_found = False

            for entry in feed.entries:
                entry_id = entry.get('id', entry.link)

                if entry_id in self.processed_entries:
                    break  # Stop, as feeds are typically sorted chronologically

                # Process new entry
                self.processed_entries.add(entry_id)
                new_entry_found = True

                # Skip printing if this is the initial population run
                if not self._initial_run_complete:
                    continue

                title = entry.title
                published_time = datetime.fromtimestamp(time.mktime(entry.published_parsed)).strftime(
                    "%Y-%m-%d %H:%M:%S")

                affected_product, latest_status = extract_incident_details(entry.summary)

                # Output to console
                print("--- 🚨 NEW INCIDENT UPDATE DETECTED 🚨 ---")
                print(f"[{published_time}] Source: {feed_name.upper()} Status")
                print(f"[{published_time}] Title: {title}")
                print(f"[{published_time}] Product: {affected_product}")
                print(f"[{published_time}] Status: {latest_status}")
                print("------------------------------------------")

            if new_entry_found:
                save_processed_entries(self.processed_entries)

        except Exception as e:
            print(f"Error checking feed {feed_name}: {e}")

    def _monitor_loop(self):
        """The core monitoring loop executed by the thread."""
        feeds = self.config.get("subscribed_feeds", [])

        # Initial check to populate state without logging
        if not self._initial_run_complete:
            print("Performing initial state check...")
            for feed in feeds:
                if feed.get('type', '').upper() == FeedType.RSS.name:
                    self._check_feed_updates(feed['rss'], feed['name'])
            self._initial_run_complete = True
            print("Initial state saved. Monitoring for *new* updates.")

        while not self._stop_event.is_set():
            # --- LOGGING THE START OF THE POLL CYCLE ---
            print(
                f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -- checked for new events ---")

            for feed in feeds:
                if feed.get('type', '').upper() == FeedType.RSS.name:
                    self._check_feed_updates(feed['rss'], feed['name'])

            self._stop_event.wait(self.interval)

    def start_monitor(self):
        """Starts the monitoring loop in a daemon thread."""
        if not self.config or not self.config.get("subscribed_feeds"):
            print("No feeds configured. Exiting.")
            return

        print(f"--- 🚀 Starting RSS Feed Monitor 🚀 ---")
        print(f"Polling {len(self.config['subscribed_feeds'])} feed(s) every {self.interval} seconds.")

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        print(f"Monitor running (ID: {self.monitor_thread.ident}). Press Ctrl+C to stop.")

    def stop_monitor(self):
        """Signals the thread to stop."""
        print("\n--- 🛑 Monitor stopped. ---")
        self._stop_event.set()


def main():
    """Application entry point."""
    try:
        # Check for required library at startup
        from bs4 import BeautifulSoup
    except ImportError:
        print("\nFATAL ERROR: The 'beautifulsoup4' library is required. Run: 'pip install beautifulsoup4'\n")
        return

    monitor = RSSMonitor()
    monitor.start_monitor()

    try:
        # Keep the main thread alive while the daemon thread runs
        while monitor.monitor_thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop_monitor()


if __name__ == "__main__":
    main()