import requests
import json
import os
import urllib3
from datetime import datetime, timedelta

API_KEY = "API KEY HERE"  
TOPICO = "All Topics"        
DATA_DIR = r"XXX-USER Direcotory Here"

CHUNK_SIZE = 10  # Número de noticias por cada archivo generado

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

def get_24h_ago_date():
    return (datetime.now() - timedelta(hours=24)).strftime('%Y-%m-%d')

def fetch_all_24h():
    # Modificado para tener hasta 200 noticias por dia
    from_date = get_24h_ago_date()
    url = (f"https://content.guardianapis.com/search?"
           f"&from-date={from_date}&api-key={API_KEY}"
           f"&show-fields=bodyText&page-size=200&order-by=newest")
    
    try:
        response = requests.get(url, timeout=20, verify=False)
        if response.status_code == 200:
            return response.json().get("response", {}).get("results", [])
        return []
    except Exception as e:
        print(f"Error en la descarga: {e}")
        return []

def save_in_chunks(full_list):
    if not full_list:
        print("No se encontraron noticias nuevas.")
        return

    timestamp = datetime.now().strftime("%Y%m%d")
    
    for i in range(0, len(full_list), CHUNK_SIZE):
        chunk = full_list[i:i + CHUNK_SIZE]
        part_number = (i // CHUNK_SIZE) + 1
        filename = f"guardian_24h_{timestamp}_part{part_number}.json"
        path = os.path.join(DATA_DIR, filename)
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(chunk, f, indent=4, ensure_ascii=False)
        
        print(f"[OK] Generado: {filename} ({len(chunk)} noticias)")

if __name__ == "__main__":
    print(f"--- Iniciando Batch Diario (Tópico: {TOPICO}) ---")
    
    all_news = fetch_all_24h()
    print(f"Total de noticias recuperadas: {len(all_news)}")
    
    save_in_chunks(all_news)
    print("--- Proceso de recolección terminado ---")