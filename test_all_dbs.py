import json
import requests

TOKEN_FILE = "notion_token.json"
NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"

# Database dagli URL forniti
DATABASES = {
    "DB1": "13b37594-0992-80bf-90c9-cf26e1c41739",
    "DB2": "2f737594-0992-8098-8e56-f6b9a3e60edc",
    "DB3": "2f737594-0992-8096-8380-efe7d7a3d172",
}

def load_token():
    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)
    return data["access_token"]

def test_database(database_id, name, token):
    """Testa l'accesso a un database."""
    url = f"{BASE_URL}/databases/{database_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
    }
    
    print(f"\n{name}: {database_id}")
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        title = "".join([t.get("plain_text", "") for t in data.get("title", [])])
        print(f"  ✓ ACCESSIBILE")
        print(f"  Titolo: {title}")
        print(f"  Record: {len(data.get('properties', {}))} proprietà")
        return True
    else:
        print(f"  ✗ Errore {response.status_code}")
        error_msg = response.json().get("message", "")[:100]
        print(f"  {error_msg}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("  TEST ACCESSO A TUTTI I DATABASE")
    print("=" * 60)
    
    token = load_token()
    
    results = {}
    for name, db_id in DATABASES.items():
        results[name] = test_database(db_id, name, token)
    
    print("\n" + "=" * 60)
    print("RIEPILOGO:")
    print("=" * 60)
    accessible = [name for name, accessible in results.items() if accessible]
    if accessible:
        print(f"Database accessibili: {', '.join(accessible)}")
    else:
        print("Nessun database accessibile. Assicurati di aver condiviso")
        print("i database con il bot 'ContentImport'")

