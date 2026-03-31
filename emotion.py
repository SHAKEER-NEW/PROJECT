def detect_emotion(text):

    fear_words = [
        "fear", "danger", "panic", "lose", "risk",
        "threat", "warning", "crisis", "collapse"
    ]

    anger_words = [
        "angry", "attack", "hate", "outrage", "corrupt"
    ]

    joy_words = [
        "happy", "success", "good", "win", "benefit"
    ]

    urgency_words = [
        "urgent", "immediately", "tomorrow", "now", "breaking", "alert"
    ]

    text_lower = text.lower()
    words = text_lower.split()

    # Count matches (word-level, case-insensitive)
    fear = sum(1 for word in words if word in fear_words)
    anger = sum(1 for word in words if word in anger_words)
    joy = sum(1 for word in words if word in joy_words)
    urgency = sum(1 for word in words if word in urgency_words)

    # Combine fear + urgency for strong impact
    fear_total = fear + urgency

    total = fear_total + anger + joy

    # No emotion detected → mostly neutral
    if total == 0:
        return {
            "Fear": 5,
            "Anger": 5,
            "Joy": 5,
            "Neutral": 85
        }

    # Convert to percentages
    fear_percent = int((fear_total / total) * 100)
    anger_percent = int((anger / total) * 100)
    joy_percent = int((joy / total) * 100)

    # Balance to 100% (handle rounding errors)
    used = fear_percent + anger_percent + joy_percent
    neutral_percent = max(0, 100 - used)

    return {
        "Fear": fear_percent,
        "Anger": anger_percent,
        "Joy": joy_percent,
        "Neutral": neutral_percent
    }


def plot_emotion_chart(emotions):
    """
    Creates a pie chart visualization of detected emotions.
    
    Args:
        emotions (dict): Dictionary with keys "Fear", "Anger", "Joy", "Neutral"
                        and percentage values
    """
    labels = list(emotions.keys())
    sizes = list(emotions.values())
    colors = ['#FF6B6B', '#FFA500', '#4ECDC4', '#95A5A6']
    explode = (0.05, 0.05, 0.05, 0)
    
    plt.figure(figsize=(8, 6))
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
            startangle=90, explode=explode, shadow=True)
    plt.title('Emotion Distribution', fontsize=16, fontweight='bold')
    plt.axis('equal')
    plt.tight_layout()
    plt.show()