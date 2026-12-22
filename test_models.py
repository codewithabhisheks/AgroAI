import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path="backend/.env")

try:
    API_KEY = os.getenv("GEMINI_API_KEY")
    genai.configure(api_key=API_KEY)
    
    models = ["gemini-1.5-flash", "gemini-pro"]
    with open("model_test_results.txt", "w", encoding="utf-8") as f:
        f.write("Starting test...\n")
        for m in models:
            try:
                model = genai.GenerativeModel(m)
                response = model.generate_content("Test")
                f.write(f"SUCCESS: {m}\n")
            except Exception as e:
                f.write(f"FAILED: {m} - {e}\n")
    print("DONE testing models.")

except Exception as e:
    with open("model_test_results.txt", "w", encoding="utf-8") as f:
        f.write(f"CRITICAL: {e}")
