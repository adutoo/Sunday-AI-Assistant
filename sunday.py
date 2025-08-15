import speech_recognition as sr
import datetime
import webbrowser
import threading
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
import subprocess
import sys
import os
import google.generativeai as genai
import time
import traceback
import requests
import re
import pyautogui
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import screen_brightness_control as sbc
import psutil
import spacy
from playsound import playsound
import pvporcupine
import pyaudio
import struct
from newsapi import NewsApiClient
import pyjokes
import pywhatkit
import pyperclip

# --- Configuration ---
WAKE_WORD = "hey sunday"
PICOVOICE_ACCESS_KEY = "" #<----------------- API HERE
GOOGLE_AI_API_KEY = "" #<----------------- API HERE
NEWS_API_KEY = "" #<----------------- API HERE
ERROR_LOG_FILE = "assistant_errors.log"
NOTES_FILE = "notes.txt"
TODO_FILE = "todo.txt"
CHAT_HISTORY_FILE = "chat_history.log"
WEATHER_API_KEY = "" #<----------------- API HERE
NLP_MODEL_DIR = "nlp_model"
REMINDER_SOUND_FILE = "reminder.mp3"

# --- Global Variables ---
current_speaker_process = None
chat_session = None
command_in_progress = threading.Event()
is_api_configured = False
keep_running = True
nlp = None
active_timers = []
newsapi = None
chat_window_persistent = False

# --- Error Logging & Initialization ---
def log_error(error_message):
    with open(ERROR_LOG_FILE, "a") as f:
        f.write(f"{datetime.datetime.now()} - ERROR: {error_message}\n")
        traceback.print_exc(file=f)
    print(f"An error occurred. Details logged to {ERROR_LOG_FILE}")

try:
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1.5

    if os.path.exists(NLP_MODEL_DIR):
        print("Loading NLP model...")
        nlp = spacy.load(NLP_MODEL_DIR)
        print("NLP model loaded successfully.")
    else:
        print(f"Error: NLP model not found at '{NLP_MODEL_DIR}'.")
        print("Please run the 'train_nlp.py' script first to train and create the model.")
        exit()
        
    if GOOGLE_AI_API_KEY and GOOGLE_AI_API_KEY != "YOUR_GOOGLE_AI_API_KEY":
        genai.configure(api_key=GOOGLE_AI_API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')
        chat_session = model.start_chat(history=[])
        is_api_configured = True
        print("Gemini AI model configured successfully.")
    else:
        model = None
        print("Warning: Google AI API Key not configured.")
        
    if NEWS_API_KEY and NEWS_API_KEY != "YOUR_NEWS_API_KEY_HERE":
        newsapi = NewsApiClient(api_key=NEWS_API_KEY)
        print("News API client configured successfully.")
    else:
        print("Warning: News API Key not configured. News features will be disabled.")

except Exception as e:
    log_error(f"Failed during initial setup: {e}")
    exit()

# --- Timer Entry Class (Unchanged) ---
class TimerEntry:
    def __init__(self, description, end_time):
        self.description = description
        self.end_time = end_time
        self.thread = None

# --- Listening Indicator Class (Unchanged) ---
class ListeningIndicator:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.wm_attributes("-topmost", True)
        self.window.wm_attributes("-alpha", 0.9)
        
        screen_width = parent.winfo_screenwidth()
        screen_height = parent.winfo_screenheight()
        self.window.geometry(f"200x50+{screen_width - 220}+{screen_height - 100}")
        
        self.canvas = tk.Canvas(self.window, bg="#1E1E1E", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        self.label = tk.Label(self.canvas, text="Listening...", font=("Arial", 12, "bold"), fg="#98FB98", bg="#1E1E1E")
        self.label.place(relx=0.5, rely=0.5, anchor="center")
        
        self.pulsing = False

    def pulse(self):
        if not self.pulsing: return
        current_alpha = self.window.attributes('-alpha')
        if current_alpha <= 0.7: self.alpha_direction = 0.02
        elif current_alpha >= 0.9: self.alpha_direction = -0.02
        
        new_alpha = current_alpha + self.alpha_direction
        self.window.attributes('-alpha', new_alpha)
        self.window.after(50, self.pulse)

    def show(self):
        self.window.deiconify()
        self.pulsing = True
        self.alpha_direction = -0.02
        self.pulse()

    def hide(self):
        self.pulsing = False
        self.window.withdraw()

# --- Chat View Class (Unchanged) ---
class ChatView:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI Assistant")
        self.root.withdraw()
        self._setup_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.update_timer_display()

    def on_close(self):
        global keep_running
        keep_running = False
        for timer_entry in active_timers:
            if timer_entry.thread:
                timer_entry.thread.cancel()
        time.sleep(0.5)
        self.root.destroy()

    def _setup_ui(self):
        self.root.geometry("450x500+100+100")
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", True)
        self.root.wm_attributes("-alpha", 0.95)
        
        main_frame = tk.Frame(self.root, bg="#2E2E2E")
        main_frame.pack(fill="both", expand=True)
        
        timers_frame = tk.Frame(main_frame, bg="#252525", bd=0)
        timers_frame.pack(side="top", fill="x", padx=10, pady=(10, 5))
        
        timers_title = tk.Label(timers_frame, text="Active Timers & Reminders", font=("Arial", 10, "bold"), bg="#252525", fg="#CCCCCC")
        timers_title.pack(pady=(2, 4))
        
        self.timers_list_frame = tk.Frame(timers_frame, bg="#252525")
        self.timers_list_frame.pack(fill="x", padx=5)
        
        chat_canvas = tk.Canvas(main_frame, bg="#2E2E2E", highlightthickness=0)
        scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=chat_canvas.yview)
        self.chat_frame = tk.Frame(chat_canvas, bg="#2E2E2E")

        self.chat_frame.bind(
            "<Configure>",
            lambda e: chat_canvas.configure(scrollregion=chat_canvas.bbox("all"))
        )

        chat_canvas.create_window((0, 0), window=self.chat_frame, anchor="nw")
        chat_canvas.configure(yscrollcommand=scrollbar.set)

        chat_canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=10)

    def clear_chat(self):
        for widget in self.chat_frame.winfo_children():
            widget.destroy()

    def add_message(self, sender, text, clear_first=False):
        if not self.root: return
        
        def _add():
            if clear_first:
                self.clear_chat()

            align = "e" if sender.lower() == "user" else "w"
            if sender.lower() == "user": bubble_color = "#005A9E"
            elif sender.lower() in ["to-do", "notes", "news", "history"]: bubble_color = "#4A4A4A"
            else: bubble_color = "#3C3C3C"
            text_color = "white"

            msg_container = tk.Frame(self.chat_frame, bg="#2E2E2E")
            msg_container.pack(fill='x', padx=10, pady=5)
            
            bubble = tk.Label(msg_container, text=text, wraplength=300, justify='left',
                              bg=bubble_color, fg=text_color, font=("Arial", 10),
                              padx=10, pady=5, relief="flat", bd=0)
            
            bubble.pack(anchor=align)

            self.root.update_idletasks()
            canvas = self.chat_frame.master
            canvas.yview_moveto(1.0)

        self.root.after(0, _add)
        
    def update_timer_display(self):
        if not keep_running: return
        
        for widget in self.timers_list_frame.winfo_children():
            widget.destroy()
            
        active_timers[:] = [t for t in active_timers if t.end_time > time.time()]

        if not active_timers:
            no_timers_label = tk.Label(self.timers_list_frame, text="None", font=("Arial", 9, "italic"), bg="#252525", fg="#888888")
            no_timers_label.pack()
        else:
            for timer_entry in active_timers:
                remaining_time = timer_entry.end_time - time.time()
                if remaining_time > 0:
                    minutes, seconds = divmod(int(remaining_time), 60)
                    time_str = f"{minutes:02d}:{seconds:02d}"
                    timer_label_text = f"{timer_entry.description}: {time_str}"
                    timer_label = tk.Label(self.timers_list_frame, text=timer_label_text, font=("Arial", 9), bg="#252525", fg="#EAEAEA")
                    timer_label.pack(anchor="w")

        self.root.after(1000, self.update_timer_display)

    def show(self):
        if not self.root: return
        self.root.after(0, self.root.deiconify)

    def hide(self):
        if not self.root: return
        self.root.after(0, self.root.withdraw)
        
    def run(self):
        self.root.mainloop()

# --- Core Functions (Unchanged) ---
def speak(text):
    global current_speaker_process, chat_view_gui
    if not text: return
    chat_view_gui.add_message("AI", text)
    try:
        python_executable = sys.executable
        script_dir = os.path.dirname(os.path.abspath(__file__))
        speaker_script_path = os.path.join(script_dir, "speaker.py")
        current_speaker_process = subprocess.Popen([python_executable, speaker_script_path, text])
    except Exception as e:
        log_error(f"Failed to run speaker.py: {e}")
def get_ai_response(prompt):
    if not is_api_configured:
        return "My AI brain is not configured. Please set the Google API key."
    try:
        response = chat_session.send_message(prompt)
        return response.text.replace('*', '')
    except Exception as e:
        log_error(f"Gemini API call failed: {e}")
        return "I'm having trouble connecting to my brain right now."
def play_reminder_sound():
    try:
        if os.path.exists(REMINDER_SOUND_FILE):
            playsound(REMINDER_SOUND_FILE)
        else:
            print(f"Reminder sound file not found: {REMINDER_SOUND_FILE}")
    except Exception as e:
        log_error(f"Could not play reminder sound: {e}")
def log_conversation(user_text, ai_text):
    with open(CHAT_HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"User: {user_text}\n")
        f.write(f"AI: {ai_text}\n\n")

# --- Action Functions (Unchanged) ---
def acknowledge(command=None):
    return "Yes?"
def open_chat_window(command=None):
    global chat_window_persistent
    chat_window_persistent = True
    chat_view_gui.show()
    return "Chat window opened."
def close_chat_window(command=None):
    global chat_window_persistent
    chat_window_persistent = False
    chat_view_gui.hide()
    return "Chat window closed."
def show_chat_history(command=None):
    try:
        if not os.path.exists(CHAT_HISTORY_FILE):
            return "You don't have any chat history yet."
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = f.read()
        if history:
            chat_view_gui.add_message("History", history, clear_first=True)
            return "Here is your chat history."
        else:
            return "Your chat history is empty."
    except Exception as e:
        log_error(f"Failed to show chat history: {e}")
        return "I couldn't read your chat history."
def start_new_session(command=None):
    global chat_session
    if is_api_configured:
        chat_session = model.start_chat(history=[])
        chat_view_gui.clear_chat()
        return "Okay, I've cleared our conversation history. Let's start fresh."
    else:
        return "I can't start a new session because my AI brain is not configured."
def system_power_control(command):
    if 'shut down' in command:
        print("EXECUTE: os.system('shutdown /s /t 1')")
        return "Shutting down the computer."
    elif 'restart' in command:
        print("EXECUTE: os.system('shutdown /r /t 1')")
        return "Restarting the computer."
    elif 'sleep' in command:
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        return "Putting the computer to sleep."
    return None
def take_screenshot(command=None):
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"screenshot_{timestamp}.png"
        pyautogui.screenshot().save(filename)
        return f"Screenshot saved as {filename}"
    except Exception as e:
        log_error(f"Failed to take screenshot: {e}")
        return "I couldn't take a screenshot."
def clipboard_read(command=None):
    try:
        clipboard_content = pyperclip.paste()
        return f"Your clipboard contains: {clipboard_content}" if clipboard_content else "Your clipboard is empty."
    except Exception as e:
        log_error(f"Failed to read clipboard: {e}")
        return "I couldn't read the clipboard."
def todo_add(command):
    item = re.sub(r'add|to my to-do list', '', command, flags=re.IGNORECASE).strip().replace("'", "")
    if item:
        with open(TODO_FILE, "a") as f:
            f.write(f"{item}\n")
        return f"I've added '{item}' to your to-do list."
    return get_ai_response(command)
def todo_show(command=None):
    try:
        if not os.path.exists(TODO_FILE):
            return "You don't have a to-do list yet."
        with open(TODO_FILE, "r") as f:
            items = [line.strip() for line in f if line.strip()]
        if items:
            chat_view_gui.add_message("To-Do", "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1)))
            return "Here's your to-do list."
        else:
            return "Your to-do list is empty."
    except Exception as e:
        log_error(f"Failed to show to-do list: {e}")
        return "I couldn't read your to-do list."
def todo_remove(command):
    try:
        item_number_match = re.search(r'number (\d+)|item (\d+)', command)
        if not item_number_match:
            return get_ai_response(command)
            
        item_to_remove = int(item_number_match.group(1) or item_number_match.group(2))
        
        with open(TODO_FILE, "r") as f:
            items = [line.strip() for line in f if line.strip()]
            
        if 0 < item_to_remove <= len(items):
            removed_item = items.pop(item_to_remove - 1)
            with open(TODO_FILE, "w") as f:
                for item in items:
                    f.write(f"{item}\n")
            return f"I've removed '{removed_item}' from your list."
        else:
            return "That item number is not on your list."
    except Exception as e:
        log_error(f"Failed to remove to-do item: {e}")
        return "I had trouble removing that item."
def get_news(command=None):
    if not newsapi:
        return "The news service is not configured."
    try:
        top_headlines = newsapi.get_top_headlines(language='en', country='us', page_size=5)
        articles = top_headlines['articles']
        if articles:
            for article in articles:
                chat_view_gui.add_message("News", f"- {article['title']}")
            return "Here are the top news headlines."
        else:
            return "I couldn't retrieve any news headlines right now."
    except Exception as e:
        log_error(f"Failed to get news: {e}")
        return "I'm having trouble fetching the news."
def tell_joke(command=None):
    return pyjokes.get_joke()
def play_youtube(command):
    topic = re.sub(r'play|on youtube', '', command, flags=re.IGNORECASE).strip()
    if topic:
        pywhatkit.playonyt(topic)
        return f"Playing {topic} on YouTube."
    return get_ai_response(command)
def get_time(command=None):
    return f"The current time is {datetime.datetime.now().strftime('%I:%M %p')}."
def set_reminder(command):
    try:
        reminder_match = re.search(r'to (.+?) in', command)
        minutes_match = re.search(r'in (\d+)', command)
        if not reminder_match or not minutes_match:
            return get_ai_response(command)
        
        reminder_text = reminder_match.group(1)
        minutes = int(minutes_match.group(1))
        delay_seconds = minutes * 60
        
        end_time = time.time() + delay_seconds
        timer_entry = TimerEntry(f"Reminder: {reminder_text}", end_time)
        
        def reminder_func():
            play_reminder_sound()
            speak(f"Reminder: {reminder_text}")
            
        timer_entry.thread = threading.Timer(delay_seconds, reminder_func)
        timer_entry.thread.daemon = True
        timer_entry.thread.start()
        
        active_timers.append(timer_entry)
        return f"Okay, I will remind you to {reminder_text} in {minutes} minutes."
    except Exception as e:
        log_error(f"Failed to set reminder: {e}")
        return "I had a problem setting that reminder."
def set_timer(command):
    try:
        minutes_match = re.search(r'(\d+)', command)
        if not minutes_match:
            return get_ai_response(command)

        minutes = int(minutes_match.group(1))
        delay_seconds = minutes * 60
        
        description = f"{minutes} Minute Timer"
        end_time = time.time() + delay_seconds
        timer_entry = TimerEntry(description, end_time)
        
        def timer_func():
            play_reminder_sound()
            speak(f"Your {minutes} minute timer is up.")

        timer_entry.thread = threading.Timer(delay_seconds, timer_func)
        timer_entry.thread.daemon = True
        timer_entry.thread.start()
        
        active_timers.append(timer_entry)
        return f"Timer set for {minutes} minutes."
    except Exception as e:
        log_error(f"Failed to set timer: {e}")
        return "I had a problem setting that timer."
def take_note(command):
    note_text = re.sub(r'take a note|note that', '', command, flags=re.IGNORECASE).strip()
    if note_text:
        with open(NOTES_FILE, "a") as f: f.write(f"- {note_text.capitalize()}\n")
        return "Got it. I've added that to your notes."
    return get_ai_response(command)
def show_notes(command=None):
    try:
        if not os.path.exists(NOTES_FILE):
            return "You don't have any notes yet."
        with open(NOTES_FILE, "r") as f:
            notes = f.read()
        if notes:
            chat_view_gui.add_message("Notes", notes)
            return "Here are your notes."
        else:
            return "Your notes are empty."
    except Exception as e:
        log_error(f"Failed to show notes: {e}")
        return "I couldn't read your notes."
def open_notes_file(command=None):
    try:
        if os.path.exists(NOTES_FILE):
            os.startfile(NOTES_FILE)
            return "Opening your notes file."
        else:
            return "You don't have a notes file yet. Try taking a note first."
    except Exception as e:
        log_error(f"Failed to open notes file: {e}")
        return "I couldn't open the notes file."
def show_timers_window(command=None):
    chat_view_gui.show()
    if not active_timers:
        return "You have no active timers or reminders."
    return None
def set_volume(command):
    try:
        level_match = re.search(r'(\d+)', command)
        if not level_match:
            return get_ai_response(command)
        level = int(level_match.group(1))
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        vol_range = volume.GetVolumeRange()
        scaled_level = vol_range[0] + (level / 100.0) * (vol_range[1] - vol_range[0])
        volume.SetMasterVolumeLevel(scaled_level, None)
        return f"Volume set to {level} percent."
    except Exception as e:
        log_error(f"Failed to set volume: {e}")
        return "I couldn't change the volume."
def set_brightness(command):
    try:
        level_match = re.search(r'(\d+)', command)
        if not level_match:
            return get_ai_response(command)
        level = int(level_match.group(1))
        sbc.set_brightness(level)
        return f"Brightness set to {level} percent."
    except Exception as e:
        log_error(f"Failed to set brightness: {e}")
        return "I couldn't change the screen brightness."
def get_system_status(command=None):
    try:
        battery = psutil.sensors_battery()
        cpu = psutil.cpu_percent(interval=1)
        battery_status = f"Battery is at {battery.percent}% and {'plugged in' if battery.power_plugged else 'unplugged'}." if battery else "No battery detected."
        return f"System status: {battery_status} CPU usage is at {cpu}%."
    except Exception as e:
        log_error(f"Failed to get system status: {e}")
        return "I was unable to retrieve system status details."
def control_media(command):
    action_map = {'play': 'playpause', 'pause': 'playpause', 'next': 'nexttrack', 'skip': 'nexttrack', 'previous': 'prevtrack', 'back': 'prevtrack'}
    for keyword, action in action_map.items():
        if keyword in command:
            pyautogui.press(action)
            return f"Media {keyword}."
    return None
def find_file(command):
    filename = re.sub(r'find file|find|locate', '', command, flags=re.IGNORECASE).strip()
    if not filename:
        return get_ai_response(command)
    
    speak(f"Searching for {filename}...")
    search_dirs = [os.path.join(os.path.expanduser("~"), d) for d in ["Desktop", "Documents", "Downloads"]]
    found_paths = [os.path.join(r, f) for d in search_dirs for r, _, files in os.walk(d) for f in files if filename.lower() in f.lower()]
    if found_paths:
        os.startfile(os.path.dirname(found_paths[0]))
        return f"I found {len(found_paths)} matching file(s)."
    else:
        return f"Sorry, I couldn't find a file named {filename}."
def get_weather(command=None):
    if not WEATHER_API_KEY or WEATHER_API_KEY == "YOUR_OPENWEATHERMAP_API_KEY":
        return "Weather API key is not configured."
    try:
        city = "Sikar"
        url = f"http://api.openweathermap.org/data/2.5/weather?appid={WEATHER_API_KEY}&q={city}&units=metric"
        data = requests.get(url).json()
        if data.get("cod") == 200:
            main, weather = data["main"], data["weather"][0]
            return f"The weather in {city} is {weather['description']} with a temperature of {main['temp']} degrees Celsius."
        else:
            return f"Sorry, there was a problem: {data.get('message', 'Could not fetch weather.')}"
    except Exception as e:
        log_error(f"Failed to get weather data: {e}")
        return "Sorry, I'm having trouble fetching the weather."
def open_target(command):
    target = re.sub(r'open', '', command, flags=re.IGNORECASE).strip()
    if not target:
        return get_ai_response(command)
    site_map = {'google': 'https://www.google.com', 'youtube': 'https://www.youtube.com'}
    if target in site_map:
        webbrowser.open(site_map[target])
        return f"Opening {target}."
    else:
        try:
            os.startfile(target)
            return f"Opening {target}."
        except Exception:
            return f"Sorry, I couldn't find or open '{target}'."
def search_web(command):
    term = re.sub(r'search for|search|google', '', command, flags=re.IGNORECASE).strip()
    if not term:
        return get_ai_response(command)
    webbrowser.open(f"https://www.google.com/search?q={term}")
    return f"Here are the search results for {term}."
def shutdown_assistant(command=None):
    global keep_running
    keep_running = False
    return "Goodbye!"

# --- Intent to Function Mapping ---
INTENT_ACTIONS = {
    "start_new_session": start_new_session,
    "show_chat_history": show_chat_history,
    "system_power": system_power_control, "take_screenshot": take_screenshot,
    "clipboard_read": clipboard_read, "todo_add": todo_add, "todo_show": todo_show,
    "todo_remove": todo_remove, "get_news": get_news, "tell_joke": tell_joke,
    "play_youtube": play_youtube, "get_time": get_time, "set_volume": set_volume,
    "set_brightness": set_brightness, "get_system_status": get_system_status,
    "control_media": control_media, "find_file": find_file, "get_weather": get_weather,
    "set_reminder": set_reminder, "set_timer": set_timer, "take_note": take_note,
    "show_notes": show_notes, "open_notes": open_notes_file, "show_timers": show_timers_window,
    "open_target": open_target, "search_web": search_web, "shutdown": shutdown_assistant,
    "acknowledge": acknowledge, "open_chat": open_chat_window, "close_chat": close_chat_window,
}

# --- NLP-based Command Processor ---
def get_intent(command):
    doc = nlp(command)
    intents = doc.cats
    top_intent = max(intents, key=intents.get)
    top_score = intents[top_intent]
    if top_score > 0.75:
        return top_intent
    return None

def process_command(command):
    if command.startswith("open "):
        return open_target(command)
        
    question_starters = ["what's", "what is", "what are", "who is", "who are", "who was", "tell me about", "explain", "define", "how to"]
    is_general_question = any(command.startswith(starter) for starter in question_starters)
    
    intent = get_intent(command)

    if is_general_question and intent not in ["get_time", "get_weather", "get_news", "show_notes", "todo_show", "get_system_status", "clipboard_read"]:
        intent = None

    if intent in INTENT_ACTIONS:
        try:
            return INTENT_ACTIONS[intent](command)
        except Exception as e:
            log_error(f"Error executing intent '{intent}': {e}")
            return "I had a problem carrying out that command."
    else:
        return get_ai_response(command)

# --- REVISED: Main Application Loop ---
def handle_command(command_text):
    try:
        intent = get_intent(command_text)
        
        if intent != 'show_chat_history':
            chat_view_gui.clear_chat()

        if intent != 'acknowledge':
            chat_view_gui.show()
            chat_view_gui.add_message("User", command_text)
        
        response_text = process_command(command_text)
        speak(response_text)
        
        if intent != 'acknowledge' and response_text:
            log_conversation(command_text, response_text)

    finally:
        if keep_running:
            intent = get_intent(command_text)
            if not chat_window_persistent and intent not in ["show_timers", "show_notes", "todo_show", "show_chat_history"]:
                chat_view_gui.root.after(4000, chat_view_gui.hide)
            command_in_progress.clear()
        else:
            chat_view_gui.on_close()

# --- Porcupine Wake Word Engine Loop ---
def listen_for_wake_word():
    global keep_running, current_speaker_process
    porcupine = None
    pa = None
    audio_stream = None
    try:
        if PICOVOICE_ACCESS_KEY == "YOUR_PICOVOICE_ACCESS_KEY_HERE":
            print("ERROR: Picovoice Access Key is not set. Please get a free key from https://console.picovoice.ai/")
            return

        porcupine = pvporcupine.create(
            access_key=PICOVOICE_ACCESS_KEY,
            keywords=['jarvis']
        )
        pa = pyaudio.PyAudio()
        audio_stream = pa.open(
            rate=porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=porcupine.frame_length
        )
        print(f"Ready and listening for '{WAKE_WORD}'...")
        
        while keep_running:
            pcm = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
            pcm_unpacked = struct.unpack_from("h" * porcupine.frame_length, pcm)
            
            keyword_index = porcupine.process(pcm_unpacked)
            if keyword_index >= 0:
                print(f"'{WAKE_WORD}' detected!")
                
                if current_speaker_process and current_speaker_process.poll() is None:
                    print("Interrupting previous speech.")
                    current_speaker_process.terminate()
                    current_speaker_process = None
                    time.sleep(0.1)
                
                listening_indicator.show()
                listen_for_command()

    except Exception as e:
        log_error(f"Porcupine initialization failed: {e}")
        print("Could not start wake word engine. Please check your Picovoice Access Key and audio devices.")
    finally:
        if audio_stream is not None:
            audio_stream.close()
        if pa is not None:
            pa.terminate()
        if porcupine is not None:
            porcupine.delete()

def listen_for_command():
    if command_in_progress.is_set(): return
    command_in_progress.set()
    
    try:
        with sr.Microphone() as source:
            print("Listening for command...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=7)
            text = recognizer.recognize_google(audio, language='en-US').lower()
            print(f"Command heard: '{text}'")
            handle_command(text)
    except sr.WaitTimeoutError:
        print("No command heard.")
        handle_command("nothing")
    except sr.UnknownValueError:
        speak("Sorry, I didn't catch that.")
        command_in_progress.clear()
    except sr.RequestError as e:
        log_error(f"Google Speech API request failed: {e}")
        speak("I'm having trouble connecting to the speech service.")
        command_in_progress.clear()
    finally:
        listening_indicator.hide()

if __name__ == "__main__":
    chat_view_gui = ChatView()
    listening_indicator = ListeningIndicator(chat_view_gui.root)
    
    listener_thread = threading.Thread(target=listen_for_wake_word, daemon=True)
    listener_thread.start()
    
    chat_view_gui.run()
    print("\nAI Assistant has shut down.")
