import json
import feedparser
from bs4 import BeautifulSoup
import os

PROCESSED_ENTRIES_FILE = "processed_entries.json"


def load_config(filename):
    """Loads configuration from a JSON file."""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading config file '{filename}': {e}")
        return None


def get_parsed_feed(feed_url):
    """Fetches and parses the RSS feed content."""
    return feedparser.parse(feed_url)


def load_processed_entries():
    """Loads processed entry IDs from the persistence file."""
    if not os.path.exists(PROCESSED_ENTRIES_FILE):
        return set()
    try:
        with open(PROCESSED_ENTRIES_FILE, 'r') as f:
            return set(json.load(f))
    except Exception:
        print("Warning: Could not load/parse processed entries file. Starting fresh.")
        return set()


def save_processed_entries(entries_set):
    """Saves the set of processed entry IDs to the persistence file."""
    try:
        with open(PROCESSED_ENTRIES_FILE, 'w') as f:
            json.dump(list(entries_set), f)
    except IOError as e:
        print(f"Error writing processed entries to file: {e}")


def extract_incident_details(summary):
    """
    Extracts affected product(s) and the latest status message,
    optimized specifically for the OpenAI status RSS feed structure.
    """
    soup = BeautifulSoup(summary, 'html.parser')

    # 1. Extract Latest Status Message
    # This message is often the text following the first <br/> tag, before the component list.
    latest_status = "No detailed status available"

    # Try to find the status text using bold tag if present (e.g., "Status: Resolved")
    status_bold = soup.find('b', string=lambda t: t and 'Status' in t)
    if status_bold:
        # Get the main status text right after the bold tag (e.g., "Resolved")
        latest_status = status_bold.get_text().replace('Status:', '').strip()

        # Then, get the descriptive message usually found after the next <br/>
        next_sibling = status_bold.next_sibling
        if next_sibling and 'br' in str(next_sibling):
            description_node = next_sibling.next_sibling
            if description_node and description_node.string:
                # Prefer the description as the 'latest status' message
                latest_status = description_node.string.strip()

    # 2. Extract Affected Product/Service (Components list is in an <ul>)
    affected_product = "N/A"
    ul_tag = soup.find('ul')
    if ul_tag:
        # Join all list items (components) into a comma-separated string
        components = [li.get_text().strip() for li in ul_tag.find_all('li')]
        affected_product = ", ".join(components)

    return affected_product, latest_status