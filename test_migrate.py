#!/usr/bin/env python3
"""Script di test per verificare la migrazione step by step."""

import json
import sys
import time
import requests

TOKEN_FILE = "notion_token.json"
SOURCE_DB_ID = "2f737594-0992-8096-8380-efe7d7a3d172"  # Taskssss
DEST_DB_ID = "2c437594-0992-81cf-8582-e909072542a9"    # Database destinazione
NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"
RATE_LIMIT_DELAY = 0.35

def load_token():
    print("📋 Caricamento token...")
    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)
    token = data["access_token"]
    print(f"   ✓ Token caricato ({len(token)} caratteri)")
    return token

def headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }

def api_request(method, url, token, json_data=None):
    """Esegue una richiesta API."""
    time.sleep(RATE_LIMIT_DELAY)
    resp = requests.request(method, url, headers=headers(token), json=json_data)
    
    if resp.status_code == 200:
        return resp.json()
    elif resp.status_code == 429:
        retry_after = int(resp.headers.get("Retry-After", 2))
        print(f"   ⏳ Rate limited. Attendo {retry_after}s...")
        time.sleep(retry_after)
        return api_request(method, url, token, json_data)
    else:
        print(f"   ✗ Errore {resp.status_code}: {resp.text[:200]}")
        return None

def test_database_access(database_id, name, token):
    """Testa l'accesso a un database."""
    print(f"\n🔍 Test accesso {name}...")
    url = f"{BASE_URL}/databases/{database_id}"
    result = api_request("GET", url, token)
    
    if result:
        title = "".join([t.get("plain_text", "") for t in result.get("title", [])])
        print(f"   ✓ Database accessibile: '{title}'")
        return True
    else:
        print(f"   ✗ Database NON accessibile")
        return False

def query_first_page(database_id, token):
    """Legge la prima pagina del database."""
    print(f"\n📄 Lettura prima pagina...")
    url = f"{BASE_URL}/databases/{database_id}/query"
    result = api_request("POST", url, token, json_data={})
    
    if result:
        pages = result.get("results", [])
        print(f"   ✓ Trovate {len(pages)} pagine")
        if pages:
            # Mostra info sulla prima pagina
            first_page = pages[0]
            props = first_page.get("properties", {})
            print(f"   ✓ Prima pagina ID: {first_page.get('id', 'N/A')[:20]}...")
            print(f"   ✓ Proprietà: {len(props)}")
        return pages
    else:
        print(f"   ✗ Errore nella lettura")
        return []

def main():
    print("\n" + "=" * 60)
    print("  TEST MIGRAZIONE NOTION")
    print("=" * 60)
    
    try:
        # Step 1: Carica token
        token = load_token()
        
        # Step 2: Test database sorgente
        if not test_database_access(SOURCE_DB_ID, "Database Sorgente", token):
            print("\n❌ Database sorgente non accessibile!")
            print("   Assicurati di aver condiviso il database con 'ContentImport'")
            sys.exit(1)
        
        # Step 3: Test database destinazione
        if not test_database_access(DEST_DB_ID, "Database Destinazione", token):
            print("\n❌ Database destinazione non accessibile!")
            print("   Assicurati di aver condiviso il database con 'ContentImport'")
            sys.exit(1)
        
        # Step 4: Leggi prima pagina sorgente
        source_pages = query_first_page(SOURCE_DB_ID, token)
        if not source_pages:
            print("\n⚠️  Nessuna pagina nel database sorgente")
            sys.exit(0)
        
        # Step 5: Leggi prima pagina destinazione
        dest_pages = query_first_page(DEST_DB_ID, token)
        print(f"\n   Database destinazione: {len(dest_pages)} pagine")
        
        print("\n" + "=" * 60)
        print("  ✓ TUTTI I TEST SUPERATI!")
        print("=" * 60)
        print("\nPuoi eseguire migrate.py per la migrazione completa.")
        
    except FileNotFoundError as e:
        print(f"\n❌ Errore: File non trovato - {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"\n❌ Errore: Token JSON non valido - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Errore inaspettato: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

