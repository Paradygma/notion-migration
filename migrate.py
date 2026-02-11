import json
import time
import requests
from datetime import datetime

# === CONFIGURAZIONE ===
SOURCE_DB_ID = "2f737594-0992-8096-8380-efe7d7a3d172"  # Taskssss
DEST_DB_ID = "2c437594-0992-81cf-8582-e909072542a9"    # Database destinazione
TOKEN_FILE = "notion_token.json"

# Limite per test (imposta a None per processare tutte le pagine)
MAX_PAGES_TO_CHECK = 10  # Es: 10 per testare solo le prime 10 pagine, None per tutte

# Matching: se True richiede match esatto nome+progetto, se False prova anche solo per nome
STRICT_MATCH = True  # Imposta a False per matching più flessibile (solo per nome se progetto non corrisponde)

# Nomi delle proprietà (ADATTA QUESTI AI NOMI REALI)
SOURCE_FILES_PROP = "Files"           # Proprietà file nel DB sorgente
DEST_FILES_PROP = "Files & media"     # Proprietà file nel DB destinazione
SOURCE_NAME_PROP = "Name"             # Proprietà titolo nel DB sorgente
SOURCE_PROJECT_PROP = "Project"       # Proprietà progetto nel DB sorgente (relation/select)
SOURCE_PROJECT_NAME_PROP = "ProjectName"  # Proprietà formula con nome progetto (DB sorgente)
DEST_PROJECT_PROP = "💼 Progetti"         # Proprietà progetto nel DB destinazione (relation/select)
DEST_PROJECT_NAME_PROP = "ProjectName"    # Proprietà formula con nome progetto (DB destinazione)

NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"
RATE_LIMIT_DELAY = 0.35  # ~3 req/sec


def load_token():
    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)
    return data["access_token"]


def headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def api_request(method, url, token, json_data=None, retries=3):
    """Esegue una richiesta API con retry e rate limiting."""
    for attempt in range(retries):
        time.sleep(RATE_LIMIT_DELAY)
        resp = requests.request(method, url, headers=headers(token), json=json_data)

        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 2))
            print(f"   Rate limited. Attendo {retry_after}s...")
            time.sleep(retry_after)
        else:
            print(f"   Errore {resp.status_code}: {resp.text[:200]}")
            if attempt == retries - 1:
                return None
    return None


# ===========================================
#  LETTURA DATABASE
# ===========================================

def query_all_pages(database_id, token, filter_obj=None):
    """Legge tutte le pagine di un database con paginazione."""
    pages = []
    has_more = True
    next_cursor = None

    while has_more:
        body = {}
        if filter_obj:
            body["filter"] = filter_obj
        if next_cursor:
            body["start_cursor"] = next_cursor

        result = api_request(
            "POST",
            f"{BASE_URL}/databases/{database_id}/query",
            token,
            json_data=body,
        )

        if not result:
            break

        pages.extend(result.get("results", []))
        has_more = result.get("has_more", False)
        next_cursor = result.get("next_cursor")
        print(f"   Letti {len(pages)} record...")

    return pages


def get_page_title(page, prop_name="Name"):
    """Estrae il titolo da un record."""
    prop = page.get("properties", {}).get(prop_name, {})
    if prop.get("type") == "title":
        return "".join(
            t.get("plain_text", "") for t in prop.get("title", [])
        ).strip()
    return ""


def get_relation_titles(page, prop_name, token):
    """Estrae i titoli delle pagine collegate in una proprietà relation."""
    prop = page.get("properties", {}).get(prop_name, {})
    if prop.get("type") != "relation":
        return []

    titles = []
    for rel in prop.get("relation", []):
        rel_page = api_request("GET", f"{BASE_URL}/pages/{rel['id']}", token)
        if rel_page:
            # Cerca la proprietà title
            for p_name, p_val in rel_page.get("properties", {}).items():
                if p_val.get("type") == "title":
                    title = "".join(
                        t.get("plain_text", "") for t in p_val.get("title", [])
                    ).strip()
                    if title:
                        titles.append(title)
                    break
    return titles


def get_select_value(page, prop_name):
    """Estrae il valore di una proprietà select."""
    prop = page.get("properties", {}).get(prop_name, {})
    if prop.get("type") == "select" and prop.get("select"):
        return prop["select"].get("name", "")
    return ""


def get_formula_value(page, prop_name):
    """
    Estrae il valore di una proprietà formula.
    Le formule possono restituire string, number, boolean, date, etc.
    """
    prop = page.get("properties", {}).get(prop_name, {})
    if prop.get("type") != "formula":
        return ""
    
    formula = prop.get("formula", {})
    if not formula:
        return ""
    
    formula_type = formula.get("type", "")
    
    if formula_type == "string":
        string_value = formula.get("string")
        if string_value is None:
            return ""
        # Può essere una lista di oggetti rich_text o direttamente una stringa
        if isinstance(string_value, list):
            return "".join(
                t.get("plain_text", "") if isinstance(t, dict) else str(t)
                for t in string_value
            ).strip()
        elif isinstance(string_value, str):
            return string_value.strip()
        else:
            return str(string_value).strip()
    elif formula_type == "number":
        num_value = formula.get("number")
        return str(num_value) if num_value is not None else ""
    elif formula_type == "boolean":
        bool_value = formula.get("boolean")
        return str(bool_value) if bool_value is not None else ""
    elif formula_type == "date":
        date_obj = formula.get("date")
        if date_obj and isinstance(date_obj, dict):
            return date_obj.get("start", "")
        return ""
    # Per altri tipi o se non c'è type, prova a estrarre il valore come stringa
    else:
        # Prova a trovare qualsiasi valore stringa
        if "string" in formula:
            string_value = formula.get("string")
            if isinstance(string_value, list):
                return "".join(
                    t.get("plain_text", "") if isinstance(t, dict) else str(t)
                    for t in string_value
                ).strip()
            elif isinstance(string_value, str):
                return string_value.strip()
        # Se non c'è string, prova a convertire in stringa
        return str(formula).strip() if formula else ""
    
    return ""


def get_project_name(page, prop_name, token, use_formula_prop=None):
    """
    Estrae il nome del progetto.
    Se use_formula_prop è specificato, usa quella proprietà formula (più veloce).
    Altrimenti gestisce 'relation', 'select', 'rich_text', 'title'.
    """
    # Se abbiamo una proprietà formula, usala (più veloce, nessuna chiamata API)
    if use_formula_prop:
        formula_value = get_formula_value(page, use_formula_prop)
        if formula_value:
            return formula_value
    
    # Altrimenti usa la proprietà originale
    prop = page.get("properties", {}).get(prop_name, {})
    prop_type = prop.get("type", "")

    if prop_type == "formula":
        return get_formula_value(page, prop_name)
    elif prop_type == "relation":
        titles = get_relation_titles(page, prop_name, token)
        return titles[0] if titles else ""
    elif prop_type == "select":
        return get_select_value(page, prop_name)
    elif prop_type == "rich_text":
        return "".join(
            t.get("plain_text", "") for t in prop.get("rich_text", [])
        ).strip()
    elif prop_type == "title":
        return "".join(
            t.get("plain_text", "") for t in prop.get("title", [])
        ).strip()
    return ""


# ===========================================
#  CONTENUTO PAGINA (BLOCCHI)
# ===========================================

def get_page_blocks(page_id, token):
    """Legge tutti i blocchi figli di una pagina."""
    blocks = []
    has_more = True
    next_cursor = None

    while has_more:
        url = f"{BASE_URL}/blocks/{page_id}/children"
        if next_cursor:
            url += f"?start_cursor={next_cursor}"

        result = api_request("GET", url, token)
        if not result:
            break

        blocks.extend(result.get("results", []))
        has_more = result.get("has_more", False)
        next_cursor = result.get("next_cursor")
        
        # Limita a 1 pagina di risultati per velocità (max 100 blocchi)
        # Rimuovi questo break se vuoi tutti i blocchi
        if len(blocks) >= 100:
            break

    return blocks


def get_blocks_recursive(page_id, token, depth=0, max_depth=3):
    """Legge blocchi ricorsivamente (inclusi blocchi nidificati)."""
    if depth > max_depth:
        return []

    blocks = get_page_blocks(page_id, token)
    result = []

    for block in blocks:
        block_copy = block.copy()
        if block.get("has_children"):
            children = get_blocks_recursive(block["id"], token, depth + 1)
            block_copy["children"] = children
        result.append(block_copy)

    return result


def clean_block_for_append(block):
    """
    Pulisce un blocco per poterlo appendere a un'altra pagina.
    Rimuove campi read-only e mantiene solo quelli necessari.
    """
    block_type = block.get("type")
    if not block_type:
        return None

    cleaned = {
        "type": block_type,
        "object": "block",
    }

    # Copia il contenuto del blocco
    if block_type in block:
        content = block[block_type].copy()
        # Rimuovi campi read-only
        for field in ["id", "created_time", "last_edited_time",
                      "created_by", "last_edited_by", "parent",
                      "archived", "has_children", "in_trash"]:
            content.pop(field, None)
        cleaned[block_type] = content

    # Gestisci i figli ricorsivamente
    if "children" in block and block["children"]:
        cleaned_children = []
        for child in block["children"]:
            cleaned_child = clean_block_for_append(child)
            if cleaned_child:
                cleaned_children.append(cleaned_child)
        if cleaned_children:
            cleaned[block_type]["children"] = cleaned_children

    return cleaned


def append_blocks_to_page(page_id, blocks, token):
    """Appende blocchi a una pagina (max 100 per richiesta)."""
    cleaned = []
    for b in blocks:
        c = clean_block_for_append(b)
        if c:
            cleaned.append(c)

    # Notion API supporta max 100 blocchi per richiesta
    for i in range(0, len(cleaned), 100):
        batch = cleaned[i:i + 100]
        result = api_request(
            "PATCH",
            f"{BASE_URL}/blocks/{page_id}/children",
            token,
            json_data={"children": batch},
        )
        if result:
            print(f"      Aggiunti {len(batch)} blocchi")
        else:
            print(f"      Errore nell'aggiungere blocchi (batch {i // 100 + 1})")


# ===========================================
#  FILE
# ===========================================

def get_files_from_property(page, prop_name):
    """Estrae i file dalla proprietà Files."""
    prop = page.get("properties", {}).get(prop_name, {})
    if prop.get("type") != "files":
        return []
    return prop.get("files", [])


def build_file_property(files):
    """
    Costruisce il payload per aggiornare una proprietà files.
    NOTA: L'API Notion supporta solo file 'external' (URL).
    I file 'file' (hosted da Notion) hanno URL temporanei (~1h).
    """
    file_entries = []
    for f in files:
        if f.get("type") == "external":
            file_entries.append({
                "type": "external",
                "name": f.get("name", "file"),
                "external": {"url": f["external"]["url"]},
            })
        elif f.get("type") == "file":
            # I file hosted da Notion hanno URL temporanei.
            # Li passiamo come external — funzionano finché non scadono.
            # Per una soluzione permanente, scarica e ri-carica altrove.
            file_entries.append({
                "type": "external",
                "name": f.get("name", "file"),
                "external": {"url": f["file"]["url"]},
            })
    return file_entries


def update_page_files(page_id, files, prop_name, token):
    """Aggiorna la proprietà file di una pagina."""
    file_payload = build_file_property(files)
    if not file_payload:
        return

    result = api_request(
        "PATCH",
        f"{BASE_URL}/pages/{page_id}",
        token,
        json_data={
            "properties": {
                prop_name: {"files": file_payload}
            }
        },
    )
    if result:
        print(f"      Aggiornati {len(file_payload)} file")
    else:
        print(f"      Errore nell'aggiornamento file")


# ===========================================
#  MATCHING E MIGRAZIONE
# ===========================================

def build_dest_pages_cache(dest_pages, token):
    """
    Costruisce una cache delle pagine destinazione con nome e progetto.
    Usa la formula ProjectName se disponibile (più veloce, nessuna chiamata API).
    Evita chiamate API ripetute durante il matching.
    """
    cache = {}
    print("   Costruzione cache pagine destinazione...")
    
    for idx, dest_page in enumerate(dest_pages, 1):
        if idx % 500 == 0:
            print(f"      Processate {idx}/{len(dest_pages)} pagine...")
        
        dest_name = get_page_title(dest_page, prop_name=get_title_prop_name(dest_page))
        # Usa la formula ProjectName se disponibile (veloce, nessuna chiamata API)
        # Altrimenti usa la proprietà relation/select (può richiedere chiamate API)
        dest_project = get_project_name(
            dest_page, 
            DEST_PROJECT_PROP, 
            token, 
            use_formula_prop=DEST_PROJECT_NAME_PROP if DEST_PROJECT_NAME_PROP else None
        )
        
        # Usa (nome, progetto) come chiave
        key = (dest_name, dest_project)
        if key not in cache:
            cache[key] = []
        cache[key].append(dest_page)
    
    print(f"   ✓ Cache costruita: {len(cache)} combinazioni nome+progetto")
    return cache


def find_matching_dest_page(source_name, source_project, dest_cache, strict_match=True):
    """
    Trova nel DB destinazione il record con stesso nome e stesso progetto.
    Usa una cache pre-costruita per evitare chiamate API.
    
    Args:
        source_name: Nome del record sorgente
        source_project: Progetto del record sorgente
        dest_cache: Cache delle pagine destinazione (dict con chiave (nome, progetto))
        strict_match: Se True, richiede match esatto di nome E progetto.
                     Se False, prova prima match completo, poi solo per nome.
    
    Returns:
        La pagina corrispondente o None se non trovata
    """
    # Prima prova: match esatto (nome + progetto)
    key = (source_name, source_project)
    if key in dest_cache:
        return dest_cache[key][0]  # Restituisci la prima pagina trovata
    
    # Seconda prova (solo se strict_match=False): match solo per nome
    if not strict_match:
        for (dest_name, dest_project), pages in dest_cache.items():
            if dest_name == source_name:
                return pages[0]  # Restituisci la prima pagina con lo stesso nome
    
    return None


def find_name_only_match(source_name, dest_cache):
    """
    Trova se esiste almeno un record con lo stesso nome (qualsiasi progetto).
    """
    for (dest_name, dest_project), pages in dest_cache.items():
        if dest_name == source_name:
            return dest_project  # Restituisci il progetto trovato
    return None


def get_title_prop_name(page):
    """Trova il nome della proprietà di tipo 'title' in un record."""
    for prop_name, prop_val in page.get("properties", {}).items():
        if prop_val.get("type") == "title":
            return prop_name
    return "Name"


# ===========================================
#  MAIN
# ===========================================

def main():
    print("\n" + "=" * 60)
    print("  MIGRAZIONE RECORD NOTION")
    print("=" * 60)

    # Carica token
    token = load_token()
    print(f"\n Token caricato.")

    # --- STEP 1: Leggi database sorgente ---
    print(f"\n[1/4] Lettura database sorgente...")
    print(f"   Database ID: {SOURCE_DB_ID}")
    source_pages = query_all_pages(SOURCE_DB_ID, token)
    print(f"   ✓ Totale record sorgente: {len(source_pages)}")

    # --- STEP 2: Filtra record con contenuto o file ---
    print(f"\n[2/4] Filtraggio record con contenuto o file...")
    pages_to_check = source_pages[:MAX_PAGES_TO_CHECK] if MAX_PAGES_TO_CHECK else source_pages
    if MAX_PAGES_TO_CHECK:
        print(f"   ⚠️  MODALITÀ TEST: controllo solo le prime {MAX_PAGES_TO_CHECK} pagine")
    print(f"   Controllo {len(pages_to_check)} record...")
    pages_to_migrate = []

    for idx, page in enumerate(pages_to_check, 1):
        if idx % 10 == 0:
            print(f"   Processati {idx}/{len(pages_to_check)} record...")
        
        has_files = len(get_files_from_property(page, SOURCE_FILES_PROP)) > 0
        has_content = len(get_page_blocks(page["id"], token)) > 0

        if has_files or has_content:
            name = get_page_title(page, get_title_prop_name(page))
            pages_to_migrate.append({
                "page": page,
                "name": name,
                "has_files": has_files,
                "has_content": has_content,
            })
            print(f"   ✓ [{idx}/{len(pages_to_check)}] '{name}' — File: {has_files} | Contenuto: {has_content}")

    # Limita a 3 record per test (opzionale)
    # pages_to_migrate = pages_to_migrate[:3]

    print(f"\n   Record da migrare: {len(pages_to_migrate)}")

    if not pages_to_migrate:
        print("\n Nessun record da migrare. Fine.")
        return

    # --- STEP 3: Leggi database destinazione ---
    print(f"\n[3/4] Lettura database destinazione...")
    print(f"   Database ID: {DEST_DB_ID}")
    dest_pages = query_all_pages(DEST_DB_ID, token)
    print(f"   ✓ Totale record destinazione: {len(dest_pages)}")
    
    # Costruisci cache delle pagine destinazione (evita chiamate API ripetute)
    dest_cache = build_dest_pages_cache(dest_pages, token)

    # --- STEP 4: Migrazione ---
    print(f"\n[4/4] Avvio migrazione...")
    migrated = 0
    skipped = 0
    errors = 0
    migrated_pages = []  # Lista delle pagine migrate con successo
    skipped_pages = []   # Lista delle pagine skippate
    error_pages = []     # Lista delle pagine con errori

    for item in pages_to_migrate:
        source_page = item["page"]
        source_name = item["name"]
        # Usa la formula ProjectName se disponibile (veloce, nessuna chiamata API)
        source_project = get_project_name(
            source_page, 
            SOURCE_PROJECT_PROP, 
            token,
            use_formula_prop=SOURCE_PROJECT_NAME_PROP if SOURCE_PROJECT_NAME_PROP else None
        )

        print(f"\n   Elaboro: '{source_name}' (Progetto: '{source_project}')")

        # Trova il record corrispondente usando la cache (veloce, senza chiamate API)
        dest_page = find_matching_dest_page(
            source_name, source_project, dest_cache, strict_match=STRICT_MATCH
        )

        if not dest_page:
            # Verifica velocemente se esiste almeno un record con lo stesso nome (ma progetto diverso)
            dest_project_found = None
            if STRICT_MATCH:
                dest_project_found = find_name_only_match(source_name, dest_cache)
            
            if dest_project_found:
                print(f"      ⚠ Match trovato solo per nome (progetto diverso: '{dest_project_found}'). Skipping.")
                skipped_pages.append({
                    "name": source_name,
                    "project": source_project,
                    "reason": f"Match solo per nome (progetto destinazione: '{dest_project_found}')"
                })
            else:
                print(f"      ⚠ Nessun match trovato nel DB destinazione. Skipping.")
                skipped_pages.append({
                    "name": source_name,
                    "project": source_project,
                    "reason": "Nessun match trovato (né per nome né per progetto)"
                })
            skipped += 1
            continue

        dest_id = dest_page["id"]
        print(f"      Match trovato: {dest_id}")

        try:
            # Migra file
            if item["has_files"]:
                files = get_files_from_property(source_page, SOURCE_FILES_PROP)
                print(f"      Copio {len(files)} file...")
                update_page_files(dest_id, files, DEST_FILES_PROP, token)

            # Migra contenuto pagina
            if item["has_content"]:
                print(f"      Copio contenuto pagina...")
                blocks = get_blocks_recursive(source_page["id"], token)
                if blocks:
                    append_blocks_to_page(dest_id, blocks, token)

            migrated += 1
            migrated_pages.append({
                "name": source_name,
                "project": source_project,
                "dest_id": dest_id,
                "has_files": item["has_files"],
                "has_content": item["has_content"]
            })
            print(f"      ✓ Migrato con successo")

        except Exception as e:
            print(f"      ✗ Errore: {e}")
            errors += 1
            error_pages.append({
                "name": source_name,
                "project": source_project,
                "error": str(e)
            })

    # --- RIEPILOGO ---
    print("\n" + "=" * 60)
    print("  RIEPILOGO MIGRAZIONE")
    print("=" * 60)
    print(f"   Totale processati: {len(pages_to_migrate)}")
    print(f"   ✓ Migrati:        {migrated}")
    print(f"   ⚠ Skippati:       {skipped}")
    print(f"   ✗ Errori:         {errors}")
    
    # Dettaglio pagine migrate
    if migrated_pages:
        print(f"\n   📋 PAGINE MIGRATE CON SUCCESSO ({len(migrated_pages)}):")
        for page in migrated_pages:
            details = []
            if page["has_files"]:
                details.append("file")
            if page["has_content"]:
                details.append("contenuto")
            details_str = " + ".join(details) if details else "nessuno"
            print(f"      ✓ '{page['name']}' (Progetto: '{page['project']}') - {details_str}")
    
    # Dettaglio pagine skippate
    if skipped_pages:
        print(f"\n   ⚠️  PAGINE SKIPPATE ({len(skipped_pages)}):")
        for page in skipped_pages[:20]:  # Mostra max 20 per non intasare
            print(f"      ⚠ '{page['name']}' (Progetto: '{page['project']}') - {page['reason']}")
        if len(skipped_pages) > 20:
            print(f"      ... e altre {len(skipped_pages) - 20} pagine skippate")
    
    # Dettaglio errori
    if error_pages:
        print(f"\n   ✗ PAGINE CON ERRORI ({len(error_pages)}):")
        for page in error_pages:
            print(f"      ✗ '{page['name']}' (Progetto: '{page['project']}')")
            print(f"        Errore: {page['error']}")
    
    print("\n Done!\n")


if __name__ == "__main__":
    main()