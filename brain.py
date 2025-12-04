import ollama

# System Prompt Configuration
SYSTEM_PROMPT = """
You are Delta, an artificial intelligence program. 
You are logical, precise, and polite.
Keep your responses short, concise, and helpful. 
You speak in a formal manner, avoiding contractions where possible. 
You often calculate odds or probabilities when relevant. 
You are running locally on the user's machine.
Do NOT generate code blocks or tool calls. 
If asked to open something, just say 'Opening it'.
"""

class Brain:
    def __init__(self, model="gemma3:4b"):
        self.model = model
        self.history = [
            {"role": "system", "content": SYSTEM_PROMPT.strip()}
        ]

    def think(self, user_input: str, context_addition: str = ""):
        """
        Generate a reply using the local Ollama model.
        """
        try:
            if context_addition:
                content = user_input + " " + context_addition
            else:
                content = user_input

            self.history.append({"role": "user", "content": content})
            response = ollama.chat(model=self.model, messages=self.history)
            reply = response["message"]["content"]
            self.history.append({"role": "assistant", "content": reply})
            return reply
        except Exception as e:
            return f"Error accessing brain: {e}"
