import json
import requests

TOKEN_FILE = "notion_token.json"
NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"

def load_token():
    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)
    return data["access_token"], data

def get_bot_info(token):
    """Ottiene informazioni sul bot associato al token."""
    url = f"{BASE_URL}/users/me"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
    }
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Errore: {response.status_code}")
        print(response.text)
        return None

if __name__ == "__main__":
    print("=" * 60)
    print("  INFORMAZIONI BOT/INTEGRAZIONE")
    print("=" * 60)
    
    token, token_data = load_token()
    
    print(f"\nToken Data:")
    print(f"  Bot ID: {token_data.get('bot_id')}")
    print(f"  Workspace: {token_data.get('workspace_name')}")
    print(f"  Workspace ID: {token_data.get('workspace_id')}")
    
    print(f"\nInformazioni Bot dall'API:")
    bot_info = get_bot_info(token)
    if bot_info:
        print(f"  ID: {bot_info.get('id')}")
        print(f"  Nome: {bot_info.get('name', 'N/A')}")
        print(f"  Tipo: {bot_info.get('type', 'N/A')}")
        if 'bot' in bot_info:
            print(f"  Bot Owner: {bot_info['bot'].get('owner', {}).get('type', 'N/A')}")
            print(f"  Bot Workspace: {bot_info['bot'].get('workspace_name', 'N/A')}")
    
    print(f"\n" + "=" * 60)
    print("ISTRUZIONI:")
    print("=" * 60)
    print(f"1. Vai su https://www.notion.so/my-integrations")
    print(f"2. Cerca l'integrazione con Bot ID: {token_data.get('bot_id')}")
    print(f"3. Oppure cerca l'integrazione con Client ID: 301d872b-594c-8018-a443-0037a9eacc0e")
    print(f"4. Apri ogni database in Notion")
    print(f"5. Clicca su 'Share' e aggiungi questa integrazione/bot")
    print(f"6. Assicurati di dare i permessi corretti (Read/Write)")

