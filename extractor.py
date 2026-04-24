import os
import json
import uuid
import re
from docx import Document

# --- CONFIGURACIÓN ---
INPUT_DIR = "input_data"
OUTPUT_DIR = "json_data"
DB_FILE = os.path.join(OUTPUT_DIR, "datos_anonimos.json")

# Grados autorizados
ALLOWED_DEGREES = [
    "Ingeniería Informática",
    "Ingeniería del Software",
    "Ingeniería de la Salud",
    "Ciberseguridad e Inteligencia Artificial",
    "Doble Grado Matemáticas e Informática"
]

# --- UTILIDADES ---
def clean_text(text):
    if not text: return ""
    return " ".join(str(text).split()).strip()

def generate_id():
    return str(uuid.uuid4())[:8]

def clean_destination(text):
    text = clean_text(text)
    lower = text.lower()
    
    # Praga (Charles University)
    if "charles university" in lower or "karlova" in lower or "physics" in lower:
        return "Charles University (Praga)"
    
    # Kosice (Pavel Safarik)
    if "safarik" in lower or "kosiciach" in lower:
        return "Pavel Josef Safarik (Kosice)"
        
    # Lille (Polytech)
    if "polytech" in lower or "lille" in lower:
        return "Polytech (Lille)"
        
    # Otros patrones comunes
    if "milan" in lower or "politecnico di milano" in lower:
        return "Politécnico de Milán"
    if "helsinki" in lower:
        return "Universidad de Helsinki"
        
    # Intentar limpiar genéricos
    text = re.sub(r'^(Faculty|School|Department|Institute) of\s+', '', text, flags=re.IGNORECASE)
    return text

def map_degree(text):
    text = clean_text(text).lower()
    if "matem" in text and ("inform" in text or "comput" in text): 
        return "Doble Grado Matemáticas e Informática"
    if "software" in text: return "Ingeniería del Software"
    if "salud" in text or "health" in text: return "Ingeniería de la Salud"
    if "ciber" in text or "ia" in text or "inteligencia" in text: return "Ciberseguridad e Inteligencia Artificial"
    return "Ingeniería Informática"

import os
import urllib.parse

# Cargar el mapeo maestro de la UMA si existe
UMA_LINKS_FILE = "uma_links_master.json"
UMA_MAPPING = {}
if os.path.exists(UMA_LINKS_FILE):
    with open(UMA_LINKS_FILE, "r", encoding="utf-8") as f:
        UMA_MAPPING = json.load(f)

# Cargar el mapeo maestro de UPJS Kosice si existe
UPJS_LINKS_FILE = "upjs_links_master.json"
UPJS_MAPPING = {}
if os.path.exists(UPJS_LINKS_FILE):
    with open(UPJS_LINKS_FILE, "r", encoding="utf-8") as f:
        UPJS_MAPPING = json.load(f)

def get_syllabus_url(code, university, degree="", subject_name=""):
    code = clean_text(code)
    university = clean_text(university).lower()
    degree_name = map_degree(degree) # Grado normalizado para buscar en el JSON
    
    if "uma" in university:
        # Intentar obtener el enlace directo del mapeo maestro
        if degree_name in UMA_MAPPING and code in UMA_MAPPING[degree_name]:
            return UMA_MAPPING[degree_name][code]
            
        # Fallback si no está en el mapeo: usar el buscador oficial de la UMA
        query = f"site:uma.es Guía Docente {code} {degree_name}"
        encoded_query = urllib.parse.quote_plus(query)
        return f"https://www.uma.es/search/?q={encoded_query}"
    
    if "charles" in university or "faculty of mathematics" in university:
        return f"https://is.cuni.cz/studium/predmety/index.php?do=predmet&kod={code}"
    
    # UPJS Kosice: buscar por nombre de asignatura en inglés
    if "safarik" in university or "kosice" in university or "košice" in university:
        # Si es un código directo (ej: ÚINF/ZLI/21), buscar por código
        if subject_name and "/" in subject_name:
            key_code = subject_name.lower().strip()
            for k, v in UPJS_MAPPING.items():
                if key_code in k or k in key_code:
                    return v["url"]
        
        if subject_name and UPJS_MAPPING:
            key = subject_name.lower().strip()
            if key in UPJS_MAPPING:
                return UPJS_MAPPING[key]["url"]
            # Fuzzy: intentar coincidencia parcial
            for k, v in UPJS_MAPPING.items():
                if key[:15] in k or k[:15] in key:
                    return v["url"]
        
        # Fallback: enlazar a la página general del programa Erasmus PF
        return "https://studijne-programy.upjs.sk/en/programme/EraPF?year=2025%2F2026"



# --- PROCESADOR DOCX ---

class AdvancedExtractor:
    def __init__(self):
        self.all_data = []
        self.bolsa_summary = {} # {degree: {count: X, subjects: set()}}

    def finalize_agreement(self, agreement):
        """Asigna roles basándose en el peso de los créditos para evitar errores."""
        if not agreement or not agreement["destination_subjects"]: return
        
        # Encontrar el que tiene más créditos
        subjects = agreement["destination_subjects"]
        max_idx = 0
        max_val = -1.0
        for i, s in enumerate(subjects):
            if s["credits"] > max_val:
                max_val = s["credits"]
                max_idx = i
        
        for i, s in enumerate(subjects):
            s["role"] = "Principal" if i == max_idx else "Complementaria"

    def process_file(self, file_path):
        print(f"📘 Procesando: {file_path}")
        try:
            doc = Document(file_path)
        except: return
        
        destination = "Desconocido"
        degree = "Ingeniería Informática"
        
        # 1. Metadata
        for table in doc.tables:
            if len(table.rows) == 0: continue
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                row_text = " ".join(cells).upper()
                
                # Grado
                if "TITULACIÓN" in row_text:
                    for i, c in enumerate(cells):
                        if "TITULACIÓN" in c.upper() and i + 1 < len(cells):
                            val = clean_text(cells[i+1])
                            if val and "CENTRO" not in val.upper():
                                degree = map_degree(val)
                                break
                
                # Universidad (Prioridad: Institución Socia)
                if "INSTITUCIÓN SOCIA" in row_text:
                    for i, c in enumerate(cells):
                        if "INSTITUCIÓN SOCIA" in c.upper() and i + 1 < len(cells):
                            val = clean_text(cells[i+1])
                            if val:
                                destination = clean_destination(val)
                                break
                
                # Centro de Destino (Solo si el anterior falló)
                if "CENTRO DE DESTINO" in row_text and "DESCONOCIDO" in destination.upper():
                    for i, c in enumerate(cells):
                        if "CENTRO DE DESTINO" in c.upper() and i + 1 < len(cells):
                            val = clean_text(cells[i+1])
                            if val and val.lower() != "centro de destino:":
                                destination = clean_destination(val)
                                break
            if "DESCONOCIDO" not in destination.upper(): break

        # 2. Equivalencias
        for table in doc.tables:
            if len(table.rows) < 3: continue
            header = [cell.text.strip().lower() for cell in table.rows[1].cells]
            if "código" in header and "materia" in " ".join(header):
                current_agreement = None
                last_uma_code = None
                
                for row in table.rows[2:]:
                    cells = [cell.text.strip() for cell in row.cells]
                    if len(cells) < 7: continue
                    
                    uma_code = cells[0]
                    uma_name = cells[1]
                    uma_cred = cells[3]
                    dest_code = cells[5]
                    dest_name = cells[6]
                    dest_cred = cells[8]

                    # Bolsa de Optatividad Check
                    if "BOLSA" in uma_name.upper():
                        if degree not in self.bolsa_summary:
                            self.bolsa_summary[degree] = {"dest_subjects": set()}
                        if dest_name:
                            self.bolsa_summary[degree]["dest_subjects"].add(clean_text(dest_name))
                        continue # No lo añadimos como item individual

                    is_continuation = (current_agreement and (not uma_code or uma_code == last_uma_code) and (not uma_name or uma_name == current_agreement["uma"][0]["name"]))

                    if uma_code and uma_code.isdigit() and not is_continuation:
                        # Guardar el anterior antes de empezar uno nuevo
                        if current_agreement:
                            self.finalize_agreement(current_agreement)
                            self.all_data.append(current_agreement)
                            
                        try: u_val = float(uma_cred.replace(',', '.'))
                        except: u_val = 6.0
                        
                        current_agreement = {
                            "id": generate_id(),
                            "destination": clean_text(destination),
                            "degree": degree,
                            "year": "Histórico",
                            "uma": [{"name": clean_text(uma_name), "credits": u_val, "url": get_syllabus_url(uma_code, "UMA", degree)}],
                            "destination_subjects": []
                        }
                        last_uma_code = uma_code
                        if dest_name:
                            try: d_val = float(dest_cred.replace(',', '.'))
                            except: d_val = 0.0
                            current_agreement["destination_subjects"].append({
                                "name": clean_text(dest_name),
                                "credits": d_val,
                                "url": get_syllabus_url(dest_code, destination, subject_name=clean_text(dest_name))
                            })
                    elif current_agreement and dest_name:
                        try: d_val = float(dest_cred.replace(',', '.'))
                        except: d_val = 0.0
                        # Evitar duplicados absurdos en la misma fila (a veces el OCR o el parseo repiten celdas)
                        if not any(s["name"] == clean_text(dest_name) for s in current_agreement["destination_subjects"]):
                            current_agreement["destination_subjects"].append({
                                "name": clean_text(dest_name),
                                "credits": d_val,
                                "url": get_syllabus_url(dest_code, destination, subject_name=clean_text(dest_name))
                            })
                
                # Guardar el último de la tabla
                if current_agreement:
                    self.finalize_agreement(current_agreement)
                    self.all_data.append(current_agreement)

    def save(self, output_path):
        # Añadir entradas consolidadas de Bolsa
        for deg, info in self.bolsa_summary.items():
            if info["dest_subjects"]:
                self.all_data.append({
                    "id": f"bolsa-{deg.lower().replace(' ', '-')}",
                    "destination": "Múltiples",
                    "degree": deg,
                    "year": "Consolidado",
                    "is_bolsa": True,
                    "uma": [{"name": "Bolsa de Optatividad (Resumen)", "credits": "Varía"}],
                    "destination_subjects": [{"name": s, "role": "Opcional"} for s in sorted(list(info["dest_subjects"]))]
                })

        # Agregación por (Asignatura UMA + Grado + Destino)
        aggregated = {}
        for d in self.all_data:
            if not d.get("uma"): continue
            
            # Siempre poner la principal primero en destination_subjects
            if "destination_subjects" in d:
                d["destination_subjects"].sort(key=lambda s: s.get("role") != "Principal")
            
            key = f"{d['uma'][0]['name'].lower()}|{d['degree'].lower()}|{d['destination'].lower()}"
            
            if key not in aggregated:
                aggregated[key] = d
                aggregated[key]["years"] = {d["year"]}
                aggregated[key]["count"] = 1
            else:
                aggregated[key]["years"].add(d["year"])
                aggregated[key]["count"] += 1
                # Si el año actual es más reciente (o no es 'Histórico'), podríamos actualizar campos si varían, 
                # pero los nombres de asignaturas ya coinciden por la clave.
        
        final = []
        for key in aggregated:
            item = aggregated[key]
            # Convertir el set de años a una lista ordenada
            years_list = sorted(list(item["years"]))
            # Quitamos 'Histórico' de los sumarios si hay años reales
            actual_years = [y for y in years_list if y.lower() != "histórico"]
            
            if actual_years:
                item["year_summary"] = ", ".join(actual_years)
                item["year"] = actual_years[-1] if len(actual_years) == 1 else f"{actual_years[0]} - {actual_years[-1]}"
            else:
                item["year_summary"] = ""
                item["year"] = ""
            
            item["years"] = years_list
            final.append(item)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(final, f, ensure_ascii=False, indent=4)
        print(f"🚀 Finalizado: {len(final)} agrupaciones únicas extraídas.")

if __name__ == "__main__":
    extractor = AdvancedExtractor()
    
    # Procesar solo DOCX como solicitado
    for file in os.listdir(INPUT_DIR):
        if file.lower().endswith('.docx') and not file.startswith('~$'):
            extractor.process_file(os.path.join(INPUT_DIR, file))
            
    extractor.save(DB_FILE)