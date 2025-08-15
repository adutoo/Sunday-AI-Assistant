Sunday AI Voice Assistant
A sophisticated, voice-activated AI assistant for your Windows PC, powered by a hybrid command system using a local spaCy NLP model and Google's Gemini AI. This assistant runs in the background, listens for the "Hey Sunday" wake word, and can perform a wide range of tasks from controlling your system to fetching real-time information.

<!-- Optional: Add a screenshot of your UI -->

Features
Offline Wake Word Detection: Uses the Porcupine engine to listen for "Hey Sunday" efficiently and privately.

Hybrid Intelligence: Combines a fast, local spaCy NLP model for common commands with the powerful Gemini AI for conversational questions.

System Control:

Shut down, restart, or put your computer to sleep.

Take screenshots.

Adjust system volume and screen brightness.

Read the contents of your clipboard.

Productivity Tools:

Create and manage a to-do list.

Take and save notes.

Set timers and reminders with sound alerts.

Information & Entertainment:

Get the latest news headlines.

Tell a joke.

Play any video or song on YouTube.

Get the current time and weather.

Interactive UI:

A modern chat window with message bubbles.

A floating indicator to show when the assistant is listening.

The ability to interrupt the assistant while it's speaking.

Getting Started
Prerequisites
Python 3.9 or higher

A Windows operating system

A working microphone

Installation & Setup
Clone the repository:

git clone https://github.com/your-username/sunday-ai-assistant.git
cd sunday-ai-assistant

Install all required libraries:

pip install -r requirements.txt

Download the spaCy language model:

python -m spacy download en_core_web_sm

Configure API Keys:
You will need to get several free API keys for the assistant to be fully functional.

Picovoice (for Wake Word):

Go to the Picovoice Console.

Sign up and copy your Access Key.

Paste it into the PICOVOICE_ACCESS_KEY variable in ai_assistant.py.

Google Gemini (for Conversational AI):

Go to Google AI Studio.

Create an API key.

Paste it into the GOOGLE_AI_API_KEY variable in ai_assistant.py.

News API (for News Headlines):

Go to newsapi.org.

Get a free API key.

Paste it into the NEWS_API_KEY variable in ai_assistant.py.

OpenWeatherMap (for Weather):

Go to openweathermap.org.

Get a free API key.

Paste it into the WEATHER_API_KEY variable in ai_assistant.py.

Train the NLP Model:
Before you can run the assistant, you must train the local NLP model. Run this command in your terminal one time:

python train_nlp.py

This will create an nlp_model folder in your project directory.

Usage
Once you have completed the setup, you can run the assistant:

python ai_assistant.py

The script will run in the background. Simply say the wake word "Hey Sunday" followed by your command.

Example Commands
System: "Hey Sunday, take a screenshot." or "Hey Sunday, restart the computer."

Productivity: "Hey Sunday, add 'finish project' to my to-do list." or "Hey Sunday, set a timer for 10 minutes."

Information: "Hey Sunday, what are the latest news headlines?" or "Hey Sunday, what's the weather like?"

Conversation: "Hey Sunday, what is the capital of Australia?"

Project Structure
ai_assistant.py: The main script that runs the assistant.

train_nlp.py: The script used to train the spaCy NLP model.

speaker.py: A helper script that handles text-to-speech.

requirements.txt: A list of all Python dependencies.

notes.txt / todo.txt / chat_history.log: Files created by the assistant to store data.