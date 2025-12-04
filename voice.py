import speech_recognition as sr
import threading
import queue
import time
import piper
import piper.config
import pygame
import os
import wave

class Voice:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.speech_queue = queue.Queue()
        self.running = True
        self.is_muted = False # Output mute
        self.is_listening_muted = False # Input mute
        
        # Start TTS thread
        self.tts_thread = threading.Thread(target=self._tts_loop, daemon=True)
        self.tts_thread.start()

    def _tts_loop(self):
        try:
            print("[DEBUG] _tts_loop started")
            # Initialize Pygame Mixer
            try:
                pygame.mixer.init()
            except Exception as e:
                print(f"[ERROR] Pygame Mixer Init failed: {e}")
                
            # Initialize Piper
            self.piper_voice = None
            print("[DEBUG] Calling load_voice()")
            self.load_voice()
            print("[DEBUG] load_voice() returned")

            print("[DEBUG] Starting TTS Loop")
            while self.running:
                try:
                    # Get (text, is_alarm) tuple
                    # print("[DEBUG] Waiting for queue...") # Too noisy
                    item = self.speech_queue.get(timeout=0.5)
                    if item:
                        text, is_alarm = item
                        
                        # Check mute status
                        if self.is_muted and not is_alarm:
                            print(f"[DEBUG] TTS Muted, skipping: {text}")
                            continue
                            
                        print(f"[DEBUG] TTS Queue received: {text}")
                        try:
                            print(f"[DEBUG] Generating Audio (Piper): {text}")
                            
                            if self.piper_voice:
                                temp_file = "temp_speech.wav"
                                
                                # Synthesize to WAV file
                                print(f"[DEBUG] Synthesizing to {temp_file}...")
                                
                                # Create config with speed
                                syn_config = piper.config.SynthesisConfig(length_scale=self.speech_speed)
                                
                                with wave.open(temp_file, "wb") as wav_file:
                                    self.piper_voice.synthesize_wav(text, wav_file, syn_config=syn_config)
                                
                                # Check file size
                                if os.path.exists(temp_file):
                                    size = os.path.getsize(temp_file)
                                    print(f"[DEBUG] Generated WAV size: {size} bytes")
                                else:
                                    print(f"[ERROR] WAV file not created!")

                                # Play Audio
                                if os.path.exists(temp_file):
                                    print(f"[DEBUG] Loading WAV into mixer...")
                                    pygame.mixer.music.load(temp_file)
                                    print(f"[DEBUG] Playing audio...")
                                    pygame.mixer.music.play()
                                    
                                    self.shutup = False
                                    
                                    # Wait for playback to finish or be cancelled
                                    while pygame.mixer.music.get_busy():
                                        if self.shutup:
                                            print(f"[DEBUG] Speech interrupted!")
                                            pygame.mixer.music.stop()
                                            break
                                        time.sleep(0.1)
                                    print(f"[DEBUG] Playback finished.")
                                        
                                    pygame.mixer.music.unload()
                                    # Clean up file
                                    try:
                                        os.remove(temp_file)
                                    except:
                                        pass
                                        
                                print(f"[DEBUG] TTS Finished speaking.")
                            else:
                                print("[ERROR] Piper voice not initialized.")
                                
                        except Exception as e:
                            print(f"[DEBUG] Piper TTS Error: {e}")
                            
                except queue.Empty:
                    pass
                except Exception as e:
                    print(f"[DEBUG] TTS Loop Error: {e}")
                    
        except Exception as e:
            print(f"[CRITICAL] _tts_loop crashed: {e}")

    def load_voice(self):
        import json
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
                model_name = config.get("voice_model", "en_GB-northern_english_male-medium.onnx")
                config_name = config.get("voice_config", "en_GB-northern_english_male-medium.onnx.json")
                self.speech_speed = config.get("speech_speed", 1.0)
                
                model_path = os.path.join("piper_models", model_name)
                config_path = os.path.join("piper_models", config_name)
                
                if os.path.exists(model_path) and os.path.exists(config_path):
                    self.piper_voice = piper.PiperVoice.load(model_path, config_path)
                    print(f"[DEBUG] Piper model loaded: {model_path}")
                else:
                    print(f"[ERROR] Piper model not found at {model_path}")
        except Exception as e:
            print(f"[ERROR] Failed to load voice config: {e}")
            # Fallback
            try:
                model_path = "piper_models/en_GB-northern_english_male-medium.onnx"
                config_path = "piper_models/en_GB-northern_english_male-medium.onnx.json"
                if os.path.exists(model_path):
                     self.piper_voice = piper.PiperVoice.load(model_path, config_path)
                     print("[DEBUG] Fallback voice loaded.")
            except Exception as e2:
                print(f"[ERROR] Fallback voice failed: {e2}")

    def set_voice(self, model_name):
        # Update config and reload
        import json
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            
            config["voice_model"] = f"{model_name}.onnx"
            config["voice_config"] = f"{model_name}.onnx.json"
            
            with open("config.json", "w") as f:
                json.dump(config, f, indent=4)
                
            # Reload in TTS thread? Or just set a flag?
            # Since TTS loop is running, we might need to signal it to reload.
            # For simplicity, let's just reload next time we speak or restart.
            # Actually, we can just call load_voice() here if it's thread safe enough.
            # Piper load might take a moment.
            self.load_voice()
            return True
        except Exception as e:
            print(f"[ERROR] Failed to set voice: {e}")
            return False

    def cancel_speech(self):
        """Interrupts current speech and clears queue."""
        print("[DEBUG] Cancelling speech...")
        self.shutup = True
        # Clear queue
        while not self.speech_queue.empty():
            try:
                self.speech_queue.get_nowait()
            except queue.Empty:
                break

    def speak(self, text, is_alarm=False):
        print(f"[DEBUG] speak() called with: {text}")
        self.shutup = False # Reset flag on new speak command? 
        # Actually, don't reset here, let the loop reset it. 
        # If we reset here, we might un-cancel a currently running stop command if called rapidly.
        # But we do want to allow new speech.
        self.speech_queue.put((text, is_alarm))

    def listen(self):
        if self.is_listening_muted:
            time.sleep(0.5) # Prevent tight loop
            return None
            
        with sr.Microphone() as source:
            print("Listening...")
            try:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                self.recognizer.pause_threshold = 1.0 # Allow longer pauses
                
                # Increased limits to prevent cutting off
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                text = self.recognizer.recognize_google(audio)
                return text.lower()
            except sr.WaitTimeoutError:
                return None
            except sr.UnknownValueError:
                return None
            except sr.RequestError:
                return None
            except Exception as e:
                print(f"Listen error: {e}")
                return None
    
    def stop(self):
        self.running = False
