# train_nlp.py
# This script trains a spaCy NLP model to understand the intent of user commands.
# You only need to run this script once to create the model.

import spacy
from spacy.training.example import Example
import random
import os

# --- 1. Define the Training Data ---
TRAIN_DATA = {
    "start_new_session": [
        "start a new session", "new chat", "clear the conversation", "let's start over"
    ],
    "show_chat_history": [
        "show the chats", "display our conversation", "show chat history", "load all chats"
    ],
    "acknowledge": [
        "nothing", "never mind", "cancel that", "it's okay"
    ],
    "open_chat": [
        "open the chat", "show the chat window", "open chat", "display the chat"
    ],
    "close_chat": [
        "close the chat", "hide the chat window", "close it", "close it now"
    ],
    "system_power": [
        "shut down the computer", "restart the pc", "put the computer to sleep", "hibernate now"
    ],
    "take_screenshot": [
        "take a screenshot", "capture the screen", "save what's on the screen", "screenshot this"
    ],
    "clipboard_read": [
        "what's on my clipboard", "read my clipboard", "tell me what I copied"
    ],
    "todo_add": [
        "add 'buy milk' to my to-do list", "add a to-do to finish the report", "new to-do item go to the gym"
    ],
    "todo_show": [
        "what's on my to-do list", "show my to-dos", "read my to-do list"
    ],
    "todo_remove": [
        "remove item number one from my to-do list", "delete to-do number 3", "remove the first item"
    ],
    "get_news": [
        "what are the latest news headlines", "tell me the news", "give me a news update"
    ],
    "tell_joke": [
        "tell me a joke", "say something funny", "make me laugh"
    ],
    "play_youtube": [
        "play bohemian rhapsody on youtube", "on youtube play some relaxing music", "play the latest movie trailer on youtube"
    ],
    "get_time": [
        "what is the time", "what's the time right now", "tell me the current time", "time please"
    ],
    "set_volume": [
        "set volume to 50", "change the sound to 70 percent", "volume 80", "sound at 20"
    ],
    "set_brightness": [
        "set brightness to 60", "change the screen brightness to 90", "brightness 100"
    ],
    "get_system_status": [
        "what's the system status", "tell me the battery status", "how much cpu am i using"
    ],
    "control_media": [
        "play the music", "pause the video", "skip this song", "next track", "previous song"
    ],
    "find_file": [
        "find the file report.docx", "locate my presentation", "can you find a file for me"
    ],
    "get_weather": [
        "what's the weather like", "tell me the forecast", "is it going to rain today"
    ],
    "set_reminder": [
        "remind me to call John in 10 minutes", "set a reminder to check the oven in 5 minutes"
    ],
    "set_timer": [
        "set a timer for 15 minutes", "start a 5 minute timer"
    ],
    "take_note": [
        "take a note", "write this down", "note that I need to buy milk"
    ],
    "show_notes": [
        "show my notes", "read my notes to me", "what's on my notepad"
    ],
    "open_notes": [
        "open all my notes", "show me the notes file", "open notes"
    ],
    "show_timers": [
        "show my timers", "what are my active reminders", "display the timers"
    ],
    "open_target": [
        "open chrome", "launch notepad", "can you open google"
    ],
    "search_web": [
        "search for the latest news", "google how to make pasta", "find information about mars"
    ],
    "shutdown": [
        "goodbye", "exit the program", "shutdown now", "turn off"
    ]
}


# --- 2. Build and Train the Model ---
def train_spacy_model(data, iterations=20):
    MODEL_DIR = "nlp_model"
    nlp = spacy.blank("en")
    textcat = nlp.add_pipe("textcat", last=True)

    for intent in data.keys():
        textcat.add_label(intent)
        
    training_examples = []
    for intent, examples in data.items():
        for text in examples:
            cats = {intent_val: 1.0 if intent_val == intent else 0.0 for intent_val in data.keys()}
            training_examples.append((text, {"cats": cats}))

    optimizer = nlp.begin_training()
    print("Starting training...")
    for i in range(iterations):
        random.shuffle(training_examples)
        losses = {}
        
        batches = spacy.util.minibatch(training_examples, size=spacy.util.compounding(4.0, 32.0, 1.001))
        for batch in batches:
            examples = []
            for text, annots in batch:
                examples.append(Example.from_dict(nlp.make_doc(text), annots))
            
            nlp.update(examples, drop=0.35, sgd=optimizer, losses=losses)
            
        print(f"Iteration {i+1}/{iterations}, Losses: {losses}")

    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
    nlp.to_disk(MODEL_DIR)
    print(f"\nModel trained and saved to '{MODEL_DIR}'")
    print("You can now run the main AI assistant script.")


if __name__ == "__main__":
    train_spacy_model(TRAIN_DATA)
