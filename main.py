import threading
import queue
import time
import sys
import re
from brain import Brain
from voice import Voice
from automation import Automation
from ui import UI
from alarms import AlarmManager

def main():
    # Initialize modules
    print("Initializing Delta...")
    try:
        brain = Brain(model="gemma3:4b")
        voice = Voice()
        automation = Automation()
        ui = UI()
        alarm_manager = AlarmManager()
    except Exception as e:
        print(f"Error initializing modules: {e}")
        return

    # Queue for communication between threads
    input_queue = queue.Queue()
    
    # Flag to stop threads
    running = True

    def listen_loop():
        while running:
            ui.update_status("LISTENING")
            text = voice.listen()
            if text:
                print(f"[DEBUG] Heard: '{text}'")
                # Wake Word Logic
                if text.startswith("delta"):
                    # Strip wake word
                    command = text.replace("delta", "", 1).strip()
                    if command:
                        ui.update_status("PROCESSING")
                        input_queue.put(command)
                    else:
                        print("[DEBUG] Wake word detected, but no command.")
                        voice.speak("Yes?")
                else:
                     print(f"[DEBUG] Ignored (No wake word): '{text}'")
            else:
                # Small sleep to prevent tight loop if listen returns immediately
                time.sleep(0.1)

    # Start listening thread
    listener_thread = threading.Thread(target=listen_loop, daemon=True)
    listener_thread.start()

    voice.speak("Delta is online.")

    while ui.running:
        # Check for alarms
        triggered_alarms = alarm_manager.check_alarms()
        for alarm_msg in triggered_alarms:
            print(f"[ALARM] {alarm_msg}")
            ui.update_conversation("System", alarm_msg)
            voice.speak(alarm_msg, is_alarm=True)

        # Render UI and check for typed input
        # Render UI and check for typed input
        typed_input = ui.render()
        
        # Sync UI mute status with Voice module
        ui.is_muted = voice.is_muted
        ui.is_listening_muted = voice.is_listening_muted
        
        if typed_input:
            if typed_input == "TOGGLE_MUTE":
                voice.is_muted = not voice.is_muted
                state = "MUTED" if voice.is_muted else "UNMUTED"
                print(f"[DEBUG] Delta is now {state}")
            elif typed_input == "TOGGLE_MIC":
                voice.is_listening_muted = not voice.is_listening_muted
                state = "MUTED" if voice.is_listening_muted else "ACTIVE"
                print(f"[DEBUG] Mic is now {state}")
            elif typed_input == "STOP_TALKING":
                print("[DEBUG] Stop Talking requested via UI")
                voice.cancel_speech()
            else:
                print(f"[DEBUG] Typed input: {typed_input}")
                ui.update_status("PROCESSING")
                input_queue.put(typed_input)

        # Check for user input
        try:
            user_input = input_queue.get_nowait()
            print(f"User: {user_input}")
            
            # Check for automation commands first (simple keywords)
            response = ""
            print(f"[DEBUG] Parsing command: '{user_input}'")
            
            # Normalize input
            clean_input = user_input.lower()
            
            # Check for automation commands first (simple keywords)
            response = ""
            print(f"[DEBUG] Parsing command: '{user_input}'")
            
            # Normalize input
            clean_input = user_input.lower()
            
            # 0. Stop Talking / Silence
            if clean_input in ["stop talking", "shut up", "silence", "be quiet", "stop speaking", "hush"]:
                voice.cancel_speech()
                response = "..." # Silent response
                # Don't speak the response if we just told it to shut up
                ui.update_conversation(user_input, "...")
                continue

            # 1. Alarms & Reminders
            if "alarm" in clean_input or "wake me" in clean_input or "remind me" in clean_input or "timer" in clean_input:
                message = None
                time_part = ""
                
                # Handle "remind me about/to X [time]"
                if "remind me" in clean_input:
                    # Try to extract message
                    if "about" in clean_input:
                        parts = clean_input.split("about", 1)[1].strip()
                    elif "to" in clean_input:
                        parts = clean_input.split("to", 1)[1].strip()
                    else:
                        parts = clean_input.split("remind me", 1)[1].strip()
                    
                    # Split message and time (heuristic: look for "in", "at", "for")
                    if " in " in parts:
                        msg_part, time_part = parts.split(" in ", 1)
                        message = msg_part.strip()
                        time_part = f"in {time_part}"
                    elif " at " in parts:
                        msg_part, time_part = parts.split(" at ", 1)
                        message = msg_part.strip()
                    elif " for " in parts: # "remind me to X for Y minutes" (ambiguous, but usually means in Y minutes)
                        msg_part, time_part = parts.split(" for ", 1)
                        message = msg_part.strip()
                        time_part = f"in {time_part}" # Treat "for" as relative duration
                    else:
                        # Assume it's just a message, ask for time? Or assume it's just time?
                        # Let's try to pass the whole thing as time if no message found, or fail gracefully
                        time_part = parts
                
                # Handle "set a timer for X"
                elif "timer" in clean_input:
                    if "for" in clean_input:
                        time_part = clean_input.split("for", 1)[1].strip()
                        # Ensure it's treated as relative
                        if "in " not in time_part:
                            time_part = f"for {time_part}"
                    elif "in" in clean_input:
                        time_part = clean_input.split("in", 1)[1].strip()
                        time_part = f"in {time_part}"
                    else:
                        time_part = clean_input.split("timer", 1)[1].strip()

                # Handle standard "alarm" phrasing
                elif "for" in clean_input:
                    time_part = clean_input.split("for", 1)[1].strip()
                elif "at" in clean_input:
                    time_part = clean_input.split("at", 1)[1].strip()
                elif "in" in clean_input:
                     time_part = clean_input.split("in", 1)[1].strip()
                     time_part = f"in {time_part}"
                
                if time_part:
                    response = alarm_manager.add_alarm(time_part, message)
                else:
                    response = "Please specify a time, e.g. 'remind me to check oven in 5 minutes'."
            
            # 2. Web Search
            elif "search for" in clean_input or "look up" in clean_input:
                query = ""
                if "search for" in clean_input:
                    query = clean_input.split("search for", 1)[1].strip()
                elif "look up" in clean_input:
                    query = clean_input.split("look up", 1)[1].strip()
                
                if query:
                    response = automation.search_web(query)
                else:
                    response = "What should I search for?"

            # 3. Complex Open & Interact (Browser Navigation)
            elif "open" in clean_input and ("go to" in clean_input or "navigate to" in clean_input):
                 # "Open Chrome and go to facebook.com"
                 try:
                     parts = clean_input.split("open", 1)[1]
                     if "go to" in parts:
                         splitter = "go to"
                     else:
                         splitter = "navigate to"
                     
                     app_part, url_part = parts.split(splitter, 1)
                     app_name = app_part.replace("and", "").strip()
                     url = url_part.strip()
                     
                     response = automation.open_browser(app_name, url)
                 except Exception as e:
                     print(f"[ERROR] parsing browser command: {e}")
                     response = brain.think(user_input)

            # 4. Complex Open & Interact (Typing)
            elif "open" in clean_input and ("write" in clean_input or "type" in clean_input):
                 # "Open Notepad and write hello"
                 try:
                     parts = clean_input.split("open", 1)[1].split("and", 1)
                     app_name = parts[0].strip()
                     action_part = parts[1].strip()
                     
                     text_to_type = ""
                     if "write" in action_part:
                         text_to_type = action_part.split("write", 1)[1].strip()
                     elif "type" in action_part:
                         text_to_type = action_part.split("type", 1)[1].strip()
                     
                     # First open the app
                     response = automation.open_app(app_name)
                     voice.speak(response)
                     
                     # Wait a bit for app to open
                     time.sleep(2) 
                     
                     # Then type
                     if text_to_type:
                         type_response = automation.type_in_app(app_name, text_to_type)
                         response += f" {type_response}"
                 except Exception as e:
                     print(f"[ERROR] parsing complex command: {e}")
                     response = brain.think(user_input)

            # 5. Type in Existing App (Regex Improved)
            elif ("type" in clean_input or "write" in clean_input) and "open" not in clean_input:
                # Patterns:
                # 1. "Type [text] in [app]"
                # 2. "Type in [app] [text]"
                # 3. "Write [text] in [app]"
                # 4. "Write in [app] [text]"
                
                try:
                    match = None
                    # Pattern 1 & 3: "Type/Write [text] in [app]"
                    # We need to be careful about "in" appearing in text. 
                    # Usually app name is at the end.
                    # Regex: (type|write) (.+) in (.+)
                    match1 = re.search(r"(?:type|write)\s+(.+)\s+in\s+(.+)", clean_input)
                    
                    # Pattern 2 & 4: "Type/Write in [app] [text]"
                    # Regex: (type|write) in\s+(\S+)\s+(.+)  (Assuming app is one word if at start, or we need to be smarter)
                    # Let's try: (type|write) in\s+(.+?)\s+(.+)
                    match2 = re.search(r"(?:type|write)\s+in\s+(.+?)\s+(.+)", clean_input)
                    
                    app_name = ""
                    text = ""
                    
                    if match2:
                        # "Type in Notepad hello world" -> app=Notepad, text=hello world
                        app_name = match2.group(1).strip()
                        text = match2.group(2).strip()
                    elif match1:
                        # "Type hello world in Notepad" -> text=hello world, app=Notepad
                        # But what if text contains "in"? "Type checking in in Notepad"
                        # Regex is greedy by default, so (.+) will eat everything until the last "in".
                        # Actually (.+) is greedy, so it might eat "checking in" and leave "Notepad".
                        # Let's verify this behavior.
                        text = match1.group(1).strip()
                        app_name = match1.group(2).strip()
                    
                    if app_name and text:
                        response = automation.type_in_app(app_name, text)
                    else:
                        # Fallback or continue to next check?
                        # If we matched "type" but failed regex, maybe it's a different command?
                        # But we are inside the 'elif type in...' block.
                        # Let's try to be helpful.
                        response = "Please specify what to type and where, e.g. 'Type hello in Notepad'."
                        
                except Exception as e:
                     response = f"Error typing: {e}"

            # 5. Simple Commands
            elif user_input.startswith("close "):
                target = user_input.replace("close ", "").strip()
                response = automation.close_app(target)
            elif "time" in user_input:
                response = automation.get_time()
            elif "create folder" in user_input:
                parts = user_input.split("folder")
                if len(parts) > 1:
                    folder_name = parts[1].strip()
                    response = automation.create_folder(folder_name)

            # 6. Generic Open (Last Resort for "open X")
            elif "open" in clean_input and len(clean_input.split()) < 10: 
                # Extract app name: take everything after "open"
                try:
                    target = clean_input.split("open", 1)[1].strip()
                    # Remove common polite words
                    for word in ["please", "can you", "could you", "the"]:
                        target = target.replace(word, "").strip()
                    
                    if target:
                        response = automation.open_app(target)
                    else:
                        response = brain.think(user_input)
                except IndexError:
                     response = brain.think(user_input)

            else:
                # Ask Brain
                response = brain.think(user_input)

            # Update UI and Speak
            ui.update_conversation(user_input, response)
            voice.speak(response)
            
            # Reset status after a bit (handled by next listen loop iteration mostly)
            
        except queue.Empty:
            pass
        
        # Small sleep to yield CPU
        time.sleep(0.01)

    # Cleanup
    running = False
    ui.close()
    sys.exit()

if __name__ == "__main__":
    main()
