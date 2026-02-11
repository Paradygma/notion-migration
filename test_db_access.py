import json
import requests

TOKEN_FILE = "notion_token.json"
SOURCE_DB_ID = "2f737594-0992-806f-baf0-000b5663f934"
DEST_DB_ID = "2c437594-0992-8129-9d97-000bf2aa599d"
NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"

def load_token():
    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)
    return data["access_token"]

def test_database_access(database_id, token):
    """Testa l'accesso a un database."""
    url = f"{BASE_URL}/databases/{database_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
    }
    
    print(f"\nTest accesso database: {database_id}")
    print(f"URL: {url}")
    
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Database accessibile!")
        print(f"  Titolo: {data.get('title', [{}])[0].get('plain_text', 'N/A')}")
        print(f"  ID: {data.get('id')}")
        return True
    else:
        print(f"✗ Errore: {response.status_code}")
        print(f"  Risposta: {response.text[:500]}")
        return False

def test_query_database(database_id, token):
    """Testa una query al database."""
    url = f"{BASE_URL}/databases/{database_id}/query"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }
    
    print(f"\nTest query database: {database_id}")
    
    response = requests.post(url, headers=headers, json={})
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Query riuscita!")
        print(f"  Record trovati: {len(data.get('results', []))}")
        return True
    else:
        print(f"✗ Errore: {response.status_code}")
        print(f"  Risposta: {response.text[:500]}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("  TEST ACCESSO DATABASE NOTION")
    print("=" * 60)
    
    token = load_token()
    print(f"\nToken caricato (primi 20 caratteri): {token[:20]}...")
    
    # Test database sorgente
    print("\n" + "-" * 60)
    print("DATABASE SORGENTE")
    print("-" * 60)
    test_database_access(SOURCE_DB_ID, token)
    test_query_database(SOURCE_DB_ID, token)
    
    # Test database destinazione
    print("\n" + "-" * 60)
    print("DATABASE DESTINAZIONE")
    print("-" * 60)
    test_database_access(DEST_DB_ID, token)
    test_query_database(DEST_DB_ID, token)

