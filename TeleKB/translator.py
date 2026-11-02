import os
import time
from google import genai
from .config import Config

class Translator:
    def __init__(self):
        if Config.GEMINI_API_KEY:
            self.client = genai.Client(api_key=Config.GEMINI_API_KEY)
            # Priority list of models to try. Fall back to older/other versions if quota exceeded.
            self.model_list = [
                "models/gemini-3.5-flash-lite",
                "models/gemini-3.1-flash-lite",
                "models/gemini-2.5-flash-lite"
            ]
        else:
            self.client = None
        self.model_cooldowns = {}
        self.cooldown_seconds = 180  # 3 minutes cooldown when rate limited

    def translate_to_korean(self, text: str) -> str:
        if not text or not self.client:
            return ""
        
        max_retries_per_model = 2
        now = time.time()
        
        # Determine model order: prioritize models not currently in cooldown
        available_models = [m for m in self.model_list if self.model_cooldowns.get(m, 0) <= now]
        if not available_models:
            # If all models are in cooldown, try the one whose cooldown expires soonest
            available_models = sorted(self.model_list, key=lambda m: self.model_cooldowns.get(m, 0))

        for model_name in available_models:
            for attempt in range(max_retries_per_model + 1):
                try:
                    prompt = f"Translate the following text to Korean. Output ONLY the translation without any explanation or quotes:\n\n{text}"
                    
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )
                    
                    if response.text and response.text.strip():
                        # Clear cooldown if previously marked
                        self.model_cooldowns.pop(model_name, None)
                        if model_name != self.model_list[0]:
                            print(f"[{model_name}] Translation succeeded (fallback).")
                        return response.text.strip()
                    
                    print(f"[{model_name}] Received empty response, trying next model...")
                    break

                except Exception as e:
                    err_str = str(e).upper()
                    # Check for retriable errors: 429 (Quota), 503 (Service Unavailable), RESOURCE_EXHAUSTED
                    is_retriable = any(code in err_str for code in ["429", "503", "RESOURCE_EXHAUSTED", "SERVICE_UNAVAILABLE"])
                    
                    if is_retriable:
                        if attempt < max_retries_per_model:
                            sleep_time = 2 * (attempt + 1)
                            print(f"[{model_name}] Service issue ({'429' if '429' in err_str else '503'}). Retrying in {sleep_time}s...")
                            time.sleep(sleep_time)
                            continue
                        else:
                            self.model_cooldowns[model_name] = time.time() + self.cooldown_seconds
                            print(f"[{model_name}] Limit/Error reached. Cooling down for {self.cooldown_seconds}s. Falling back to next model...")
                            break # Move to the next model in model_list
                    
                    print(f"Translation error with {model_name}: {e}")
                    # For non-retriable errors, also apply cooldown so subsequent messages don't repeat it
                    self.model_cooldowns[model_name] = time.time() + self.cooldown_seconds
                    break 
        
        return ""
