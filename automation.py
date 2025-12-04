import os
import subprocess
import datetime
import platform
import string

class Automation:
    def __init__(self):
        self.start_menu_apps = {}
        self._refresh_start_menu_apps()

    def _refresh_start_menu_apps(self):
        """Scans Start Menu folders for shortcuts."""
        if platform.system() != "Windows":
            return

        paths = [
            os.path.join(os.environ["ProgramData"], "Microsoft", "Windows", "Start Menu", "Programs"),
            os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs")
        ]

        print("[DEBUG] Scanning Start Menu for apps...")
        for path in paths:
            if os.path.exists(path):
                # Recursive search for .lnk files
                for root, dirs, files in os.walk(path):
                    for file in files:
                        if file.lower().endswith(".lnk"):
                            # Store clean name -> full path
                            name = os.path.splitext(file)[0].lower()
                            clean_name = name.translate(str.maketrans('', '', string.punctuation))
                            self.start_menu_apps[clean_name] = os.path.join(root, file)
                            # Also store original name for fuzzy matching
                            self.start_menu_apps[name] = os.path.join(root, file)
        print(f"[DEBUG] Found {len(self.start_menu_apps)} apps in Start Menu.")

    def open_app(self, app_name):
        # Clean app name (remove punctuation like periods)
        clean_app_name = app_name.translate(str.maketrans('', '', string.punctuation)).lower().strip()
        print(f"[DEBUG] Trying to open app: '{app_name}' (clean: '{clean_app_name}')")
        
        # 1. Handle Special Folders
        special_folders = {
            "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
            "documents": os.path.join(os.path.expanduser("~"), "Documents"),
            "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
            "pictures": os.path.join(os.path.expanduser("~"), "Pictures"),
            "music": os.path.join(os.path.expanduser("~"), "Music"),
            "videos": os.path.join(os.path.expanduser("~"), "Videos")
        }
        
        if clean_app_name in special_folders:
            path = special_folders[clean_app_name]
            if os.path.exists(path):
                try:
                    os.startfile(path)
                    return f"Opening {app_name} folder..."
                except Exception as e:
                    return f"Error opening {app_name}: {e}"
            else:
                return f"Could not find {app_name} folder."

        # 2. Handle UWP Apps / Special Commands
        uwp_apps = {
            "microsoft store": "ms-windows-store:",
            "windows store": "ms-windows-store:",
            "store": "ms-windows-store:",
            "settings": "ms-settings:",
            "calculator": "calc",
            "notepad": "notepad",
            "paint": "mspaint",
            "cmd": "cmd",
            "command prompt": "cmd",
            "terminal": "wt",
            "powershell": "powershell",
            "explorer": "explorer",
            "file explorer": "explorer",
            "edge": "msedge",
            "chrome": "chrome",
            "firefox": "firefox"
        }
        
        if clean_app_name in uwp_apps:
            try:
                # Use start command for URIs
                cmd = uwp_apps[clean_app_name]
                if "ms-" in cmd:
                     subprocess.Popen(f"start {cmd}", shell=True)
                else:
                     # For simple commands like 'calc', os.startfile might not work if it's not a path
                     # But subprocess.Popen with shell=True usually works for PATH commands
                     subprocess.Popen(f"start {cmd}", shell=True)
                return f"Opening {app_name}..."
            except Exception as e:
                return f"Error opening {app_name}: {e}"

        # 3. Search Start Menu (NEW)
        # Exact match first
        if clean_app_name in self.start_menu_apps:
            try:
                os.startfile(self.start_menu_apps[clean_app_name])
                return f"Opening {app_name}..."
            except Exception as e:
                return f"Error opening {app_name}: {e}"
        
        # Fuzzy match in Start Menu
        for name, path in self.start_menu_apps.items():
            if clean_app_name in name or name in clean_app_name:
                try:
                    os.startfile(path)
                    return f"Opening {name}..."
                except Exception as e:
                    return f"Error opening {name}: {e}"

        # 4. Search Desktop for Shortcuts
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.exists(desktop_path):
            print(f"[DEBUG] Searching Desktop for '{app_name}'...")
            try:
                files = os.listdir(desktop_path)
                for file in files:
                    filename_no_ext = os.path.splitext(file)[0].lower()
                    clean_filename = filename_no_ext.translate(str.maketrans('', '', string.punctuation))
                    
                    if clean_app_name in clean_filename or clean_filename in clean_app_name:
                        full_path = os.path.join(desktop_path, file)
                        try:
                            os.startfile(full_path)
                            return f"Opening {file}..."
                        except Exception as e:
                            return f"Error opening {file}: {e}"
            except Exception as e:
                print(f"[DEBUG] Desktop Search Error: {e}")

        # 5. Search Downloads for Installers/Apps
        downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
        if os.path.exists(downloads_path):
            print(f"[DEBUG] Searching Downloads for '{app_name}'...")
            try:
                files = os.listdir(downloads_path)
                for file in files:
                    if file.lower().endswith(('.exe', '.msi', '.lnk', '.bat')):
                        filename_no_ext = os.path.splitext(file)[0].lower()
                        clean_filename = filename_no_ext.translate(str.maketrans('', '', string.punctuation))
                        
                        if clean_app_name in clean_filename or clean_filename in clean_app_name:
                            full_path = os.path.join(downloads_path, file)
                            try:
                                os.startfile(full_path)
                                return f"Opening {file}..."
                            except Exception as e:
                                return f"Error opening {file}: {e}"
            except Exception as e:
                print(f"[DEBUG] Downloads Search Error: {e}")

        # 6. Fallback: Try to run as command
        try:
            if platform.system() == "Windows":
                subprocess.Popen(f"start {app_name}", shell=True)
                return f"Attempting to open {app_name}..."
            elif platform.system() == "Darwin": # macOS
                subprocess.Popen(["open", "-a", app_name])
            else: # Linux
                subprocess.Popen([app_name])
            return f"Opening {app_name}..."
        except Exception as e:
            return f"Failed to open {app_name}: {e}"

    def close_app(self, app_name):
        try:
            if platform.system() == "Windows":
                os.system(f"taskkill /f /im {app_name}.exe")
            else:
                os.system(f"pkill {app_name}")
            return f"Closing {app_name}..."
        except Exception as e:
            return f"Failed to close {app_name}: {e}"

    def create_folder(self, folder_name):
        try:
            if not os.path.exists(folder_name):
                os.makedirs(folder_name)
                return f"Created folder: {folder_name}"
            else:
                return f"Folder {folder_name} already exists."
        except Exception as e:
            return f"Error creating folder: {e}"

    def get_time(self):
        now = datetime.datetime.now()
        return f"The current time is {now.strftime('%I:%M %p')}."

    def search_web(self, query):
        try:
            import webbrowser
            url = f"https://www.google.com/search?q={query}"
            webbrowser.open(url)
            return f"Searching the web for '{query}'..."
        except Exception as e:
            return f"Error searching web: {e}"

    def type_in_app(self, app_name, text):
        """
        Uses PowerShell to focus an app and type text.
        """
        try:
            # Escape special characters for SendKeys
            special_chars = {'+': '{+}', '^': '{^}', '%': '{%}', '~': '{~}', 
                             '(': '{(}', ')': '{)}', '{': '{{}', '}': '{}}',
                             '[': '{[}', ']': '{]}'}
            
            escaped_text = ""
            for char in text:
                if char in special_chars:
                    escaped_text += special_chars[char]
                else:
                    escaped_text += char
            
            # Escape single quotes for PowerShell string
            ps_text = escaped_text.replace("'", "''")
            
            # Create a temporary PowerShell script
            ps_content = f"""
            Add-Type -AssemblyName System.Windows.Forms
            $shell = New-Object -ComObject WScript.Shell
            if ($shell.AppActivate('{app_name}')) {{
                Start-Sleep -Milliseconds 500
                [System.Windows.Forms.SendKeys]::SendWait('{ps_text}')
            }} else {{
                Write-Host "Could not focus {app_name}"
            }}
            """
            
            ps_path = os.path.join(os.environ["TEMP"], "delta_type.ps1")
            with open(ps_path, "w") as f:
                f.write(ps_content)
            
            # Run the PowerShell script
            subprocess.Popen(f"powershell -ExecutionPolicy Bypass -File {ps_path}", shell=True)
            
            return f"Typing in {app_name}..."
        except Exception as e:
            return f"Error typing in app: {e}"

    def open_browser(self, app_name, url):
        """
        Opens a specific browser to a URL.
        """
        browsers = {
            "chrome": "chrome",
            "google chrome": "chrome",
            "edge": "msedge",
            "microsoft edge": "msedge",
            "firefox": "firefox",
            "mozilla firefox": "firefox"
        }
        
        clean_app = app_name.lower().strip()
        if clean_app in browsers:
            cmd = browsers[clean_app]
            # Ensure URL has protocol
            if not url.startswith("http"):
                url = "https://" + url
            
            try:
                subprocess.Popen(f"start {cmd} {url}", shell=True)
                return f"Opening {url} in {app_name}..."
            except Exception as e:
                return f"Error opening browser: {e}"
        else:
            return f"I don't know how to open URLs in '{app_name}'. Try Chrome or Edge."
