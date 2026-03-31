import json
import pandas as pd
import requests
import os
import sys
import logging
from datetime import datetime
from dotenv import load_dotenv

# Add the project root to sys.path so we can import train_model
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from train_model import train_full_model

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()

FEEDBACK_FILE = "feedback.json"
FAKE_CSV = "Fake.csv"
TRUE_CSV = "True.csv"
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

def process_feedback():
    """
    Reads feedback.json and appends verified claims to the appropriate CSV files.
    Format: {"text": "...", "predicted_label": "REAL/FAKE", "actual_correct": "Yes/No", ...}
    """
    if not os.path.exists(FEEDBACK_FILE):
        logger.info("No feedback file found. Skipping feedback processing.")
        return 0

    new_true_claims = []
    new_fake_claims = []

    try:
        with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                    text = data.get("text", "").strip()
                    pred = data.get("predicted_label", "").upper()
                    correct = data.get("actual_correct", "").capitalize() # "Yes" or "No"

                    if not text:
                        continue

                    # Logic: 
                    # If system said REAL and user said Yes -> REAL
                    # If system said REAL and user said No -> FAKE
                    # If system said FAKE and user said Yes -> FAKE
                    # If system said FAKE and user said No -> REAL
                    
                    final_label = ""
                    if pred == "REAL":
                        final_label = "TRUE" if correct == "Yes" else "FAKE"
                    elif pred == "FAKE":
                        final_label = "FAKE" if correct == "Yes" else "TRUE"

                    # Prepare row for CSV (title, text, subject, date)
                    row = {
                        "title": text[:100],  # Use first 100 chars as title
                        "text": text,
                        "subject": "user_feedback",
                        "date": datetime.now().strftime("%B %d, %Y")
                    }

                    if final_label == "TRUE":
                        new_true_claims.append(row)
                    else:
                        new_fake_claims.append(row)
                        
                except json.JSONDecodeError:
                    continue

        # Append to CSVs
        if new_true_claims:
            df_true = pd.DataFrame(new_true_claims)
            df_true.to_csv(TRUE_CSV, mode='a', header=False, index=False)
            logger.info(f"Added {len(new_true_claims)} new claims to {TRUE_CSV}")

        if new_fake_claims:
            df_fake = pd.DataFrame(new_fake_claims)
            df_fake.to_csv(FAKE_CSV, mode='a', header=False, index=False)
            logger.info(f"Added {len(new_fake_claims)} new claims to {FAKE_CSV}")

        # Clear feedback file after processing
        open(FEEDBACK_FILE, "w").close()
        return len(new_true_claims) + len(new_fake_claims)

    except Exception as e:
        logger.error(f"Error processing feedback: {e}")
        return 0

def fetch_latest_news():
    """
    Fetches latest top headlines from trusted sources to keep the True.csv fresh.
    """
    if not NEWSAPI_KEY:
        logger.warning("NEWS_API_KEY not found. Skipping news sync.")
        return 0

    url = f"https://newsapi.org/v2/top-headlines?language=en&pageSize=20&apiKey={NEWSAPI_KEY}"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        if data.get("status") != "ok":
            logger.error(f"NewsAPI Error: {data.get('message')}")
            return 0

        articles = data.get("articles", [])
        new_entries = []

        for art in articles:
            title = art.get("title", "")
            content = art.get("content", art.get("description", ""))
            if not title or not content:
                continue

            new_entries.append({
                "title": title,
                "text": content,
                "subject": "auto_sync_news",
                "date": datetime.now().strftime("%B %d, %Y")
            })

        if new_entries:
            df = pd.DataFrame(new_entries)
            df.to_csv(TRUE_CSV, mode='a', header=False, index=False)
            logger.info(f"Synced {len(new_entries)} fresh news articles to {TRUE_CSV}")
            return len(new_entries)

    except Exception as e:
        logger.error(f"Error fetching news: {e}")
        return 0

def run_auto_update():
    """
    Main auto-update loop.
    """
    logger.info("🚀 Starting Auto-Update Cycle...")
    
    feedback_count = process_feedback()
    news_count = fetch_latest_news()
    
    total_new = feedback_count + news_count
    
    if total_new > 0:
        logger.info(f"✨ Found {total_new} new data points. Retraining model...")
        train_full_model()
        logger.info("✅ Auto-Update Cycle Completed Successfully.")
    else:
        logger.info("ℹ️ No new data found. Training skipped.")

if __name__ == "__main__":
    run_auto_update()
