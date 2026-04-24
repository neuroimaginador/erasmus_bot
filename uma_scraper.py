import requests
from bs4 import BeautifulSoup
import json
import re
import time

# Mapeo de URLs de portales de guías docentes por titulación
URLS = {
    "Doble Grado Matemáticas e Informática": "https://www.uma.es/centers/subjects_center/etsi-informatica/5310/",
    "Ingeniería Informática": "https://www.uma.es/centers/subjects_center/etsi-informatica/5389/",
    "Ingeniería del Software": "https://www.uma.es/centers/subjects_center/etsi-informatica/5388/",
    "Ingeniería de la Salud": "https://www.uma.es/centers/subjects_center/etsi-informatica/5157/",
    "Ciberseguridad e Inteligencia Artificial": "https://www.uma.es/centers/subjects_center/ETSI-informatica/5381/"
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def scrape_links():
    master_mapping = {}

    for degree, url in URLS.items():
        print(f"🔍 Scrapeando {degree}...")
        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code != 200:
                print(f"  ❌ Error {response.status_code} en {url}")
                continue
            
            soup = BeautifulSoup(response.text, 'html.parser')
            degree_map = {}
            
            # En la UMA, las asignaturas suelen estar en filas de tabla <tr>
            # El código está en un <td scope="row"> y el enlace en un <th> <a href="...">
            rows = soup.find_all('tr')
            for row in rows:
                td_code = row.find('td', {'scope': 'row'})
                if td_code:
                    code = td_code.text.strip()
                    link_tag = row.find('a', href=True)
                    if link_tag and "/subject/" in link_tag['href']:
                        href = link_tag['href']
                        full_url = href if href.startswith("http") else "https://www.uma.es" + href
                        # Solo códigos de 3 o más dígitos (evitar curso/cuatrimestre si coinciden)
                        if code.isdigit() and len(code) >= 3:
                            degree_map[code] = full_url
            
            master_mapping[degree] = degree_map
            print(f"  ✅ Encontradas {len(degree_map)} asignaturas.")
            time.sleep(1)
            
        except Exception as e:
            print(f"  ❌ Error en {degree}: {e}")

    # Guardar mapa maestro
    with open("uma_links_master.json", "w", encoding="utf-8") as f:
        json.dump(master_mapping, f, indent=2, ensure_ascii=False)
    
    print("\n🚀 Mapa maestro guardado en 'uma_links_master.json'")

if __name__ == "__main__":
    scrape_links()
