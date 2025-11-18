
# Project: Prod up hai kya??

## 🚀 How the status monitoring works

The application uses a **daemon thread** to execute a continuous, scheduled polling loop without blocking the main program. 
This approach effectively mimics an event-based system by regularly checking for changes in centralized feeds.

1.  **Initialization and State Loading:** The `RSSMonitor` class initializes by loading the list of feeds from `config.json` and retrieving previously processed entry IDs from `processed_entries.json`. This persistence prevents repeated logging of old incidents after a program restart.
2.  **Initial State Check:** On the first run (or if the state file is empty), the monitor quickly fetches all feeds once to populate the `processed_entries` set without logging anything. This establishes the current "baseline" state.
3.  **Polling Loop:** The daemon thread executes `_monitor_loop` every **$N$ seconds** (defined by `check_interval_seconds`).
4.  **Change Detection:** For each feed, the script parses the content (`get_parsed_feed`) and iterates through the entries. If an entry's unique ID is **not** in the `processed_entries` set, it's considered a **new update/incident**.
5.  **Logging and Persistence:** New updates are immediately logged to the console (after running through the specialized `extract_incident_details` function) and their IDs are added to the `processed_entries` set. The set is then written back to `processed_entries.json`, ensuring the state is saved efficiently.

-----

## 📈 Scalability to Hundreds of Feeds

This architecture is highly scalable for monitoring hundreds of RSS feeds, especially compared to scraping static HTML pages:

  * **Lightweight Polling:** RSS and Atom feeds are **small XML files**. Checking 100 small XML files is significantly faster and uses far less bandwidth and CPU than scraping and processing 100 large, dynamic HTML status pages.
  * **Thread Safety:** By containing the state (the `processed_entries` set) within the `RSSMonitor` instance (rather than a global), and using a single dedicated polling thread, the application avoids complex concurrency issues typically associated with multi-threading.
  * **Efficient Persistence:** Using a `set` for change detection is extremely fast ($O(1)$ lookup time), and saving the state to a file only occurs when a *new entry* is found, minimizing disk I/O.
  * **Configuration Flexibility:** Adding a new feed simply requires updating the `config.json` file. The code handles the iteration over any number of feeds automatically.

-----

## ⚙️ How to Run the Project

The core dependency for this project is the ability to parse RSS feeds and handle complex HTML/XML structures within the feed summaries.

### 1\. Requirements

You'll need the following libraries. If you were to create a `requirements.txt` file, it would look like this:

```
# requirements.txt
feedparser
beautifulsoup4
```

### 2\. Setup

1.  **Install Dependencies:** Open your terminal and run the following command:

    ```bash
    pip install -r requirements.txt
    # or: pip install feedparser beautifulsoup4
    ```

2.  **Create Configuration:** Ensure you have the following feeds defined in a file named **`config.json`**:

    ```json
    {
        "subscribed_feeds": [
            {
                "type": "RSS",
                "name": "openai",
                "rss": "https://status.openai.com/history.rss"
            }
        ],
        "check_interval_seconds": 5
    }
    ```

3.  **Run the Monitor:** Execute the main Python script:

    ```bash
    python main.py
    ```

The monitor will start in the background, perform the initial state check, and then begin polling every 5 seconds, logging any new updates it finds.