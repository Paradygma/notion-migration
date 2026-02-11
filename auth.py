import webbrowser
import json
import base64
from flask import Flask, request
import requests

# === CONFIGURAZIONE ===
CLIENT_ID = "301d872b-594c-8018-a443-0037a9eacc0e"
CLIENT_SECRET = "secret_H1KbCEIKLMmPVbIjYUAVK8c8tmil1vIPwp1jAjln6sB"
REDIRECT_URI = "https://localhost:3000/callback"
TOKEN_FILE = "notion_token.json"

app = Flask(__name__)


def get_auth_url():
    """Genera l'URL di autorizzazione OAuth."""
    return (
        f"https://api.notion.com/v1/oauth/authorize"
        f"?client_id={CLIENT_ID}"
        f"&response_type=code"
        f"&owner=user"
        f"&redirect_uri={REDIRECT_URI}"
    )


def exchange_code_for_token(code):
    """Scambia il code OAuth per un access token."""
    credentials = f"{CLIENT_ID}:{CLIENT_SECRET}"
    encoded = base64.b64encode(credentials.encode()).decode()

    response = requests.post(
        "https://api.notion.com/v1/oauth/token",
        headers={
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/json",
        },
        json={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
    )

    if response.status_code == 200:
        token_data = response.json()
        with open(TOKEN_FILE, "w") as f:
            json.dump(token_data, f, indent=2)
        print(f"\n Token salvato in {TOKEN_FILE}")
        print(f"   Access Token: {token_data['access_token'][:20]}...")
        return token_data
    else:
        print(f"\n Errore: {response.status_code}")
        print(response.json())
        return None


@app.route("/callback")
def callback():
    """Gestisce il callback OAuth."""
    code = request.args.get("code")
    error = request.args.get("error")

    if error:
        return f"Errore: {error}", 400

    if code:
        token_data = exchange_code_for_token(code)
        if token_data:
            # Chiudi il server dopo aver ottenuto il token
            func = request.environ.get("werkzeug.server.shutdown")
            if func:
                func()
            return "Autorizzazione completata! Puoi chiudere questa finestra."

    return "Nessun code ricevuto.", 400


def load_token():
    """Carica il token salvato."""
    try:
        with open(TOKEN_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


if __name__ == "__main__":
    print("\n=== Notion OAuth Flow ===")
    print("\nAprendo il browser per l'autorizzazione...\n")
    webbrowser.open(get_auth_url())

    # Avvia il server Flask per ricevere il callback
    # NOTA: per HTTPS locale potresti dover usare:
    #   app.run(port=3000, ssl_context='adhoc')  (richiede pyOpenSSL)
    #   oppure cambiare il redirect URI a http://localhost:3000/callback
    app.run(port=3000, ssl_context="adhoc")