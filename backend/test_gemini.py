import sys
sys.path.append('.')
from app.config import settings

print(f"Provider: {settings.llm_provider}")
print(f"Gemini Key: {settings.gemini_api_key[:5]}... (length: {len(settings.gemini_api_key)})")

try:
    import langchain_google_genai
    from langchain_google_genai import ChatGoogleGenerativeAI
    print("langchain_google_genai imported successfully!")
except Exception as e:
    print(f"Import error: {e}")

try:
    from app.utils.embedding_utils import get_llm
    llm = get_llm()
    print("get_llm() returned successfully!")
except Exception as e:
    print(f"get_llm error: {e}")
