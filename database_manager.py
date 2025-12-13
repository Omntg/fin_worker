import json
import os
from supabase import create_client, Client

def get_supabase_client() -> Client:
    """
    Initializes and returns the Supabase client.
    Priority:
    1. Environment Variables (GitHub Actions / Cloud)
    2. secrets.json (Local Development)
    """
    try:
        # 1. Try Environment Variables
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_KEY")

        # 2. Try secrets.json if env vars are missing
        if not url or not key:
            secrets_path = "secrets.json"
            if os.path.exists(secrets_path):
                with open(secrets_path, "r") as f:
                    secrets = json.load(f)
                url = secrets.get("SUPABASE_URL")
                key = secrets.get("SUPABASE_KEY")
            
        if not url or not key:
            raise ValueError("❌ SUPABASE_URL or SUPABASE_KEY is missing. Set them in ENV or secrets.json.")

        # Temizlik (Whitespace/Newline)
        if url:
            url = url.strip().replace('\n', '').replace('\r', '')
        if key:
            key = key.strip().replace('\n', '').replace('\r', '')

        # 3. Create Client
        supabase: Client = create_client(url, key)
        return supabase

    except Exception as e:
        print(f"❌ Error initializing Supabase client: {e}")
        raise

if __name__ == "__main__":
    print("🚀 Testing Supabase Connection...")
    try:
        client = get_supabase_client()
        print("✅ Client initialized successfully.")
        print(f"🔗 Connected to: {client.supabase_url}")
        
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
