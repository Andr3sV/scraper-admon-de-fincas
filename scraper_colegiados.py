#!/usr/bin/env python3
"""
Scraper para el directorio de colegiados de CAFBL
Extrae nombre, dirección y teléfono de los colegiados
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from urllib.parse import urljoin
import json

def get_page_content(url):
    """Obtiene el contenido de una página web"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Error al obtener la página: {e}")
        return None

def extract_colegiados_data(html_content):
    """Extrae los datos de los colegiados del HTML"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    print("Analizando la estructura de la página...")
    
    # Obtener el texto de la página para análisis
    page_text = soup.get_text()
    
    # Buscar scripts que puedan contener datos JSON
    scripts = soup.find_all('script')
    data_found = False
    
    for script in scripts:
        if script.string and ('colegiados' in script.string.lower() or 'directorio' in script.string.lower()):
            print("Encontrado script con datos de colegiados")
            try:
                script_content = script.string
                if 'window.' in script_content or 'var ' in script_content:
                    print("Script encontrado, analizando contenido...")
                    data_found = True
                    break
            except:
                continue
    
    if not data_found:
        print("No se encontraron scripts con datos, buscando en el HTML...")
        
        # Buscar elementos que contengan información de contacto
        contact_elements = soup.find_all(['div', 'span', 'p'], class_=re.compile(r'contact|direccion|telefono|nombre', re.I))
        
        if contact_elements:
            print(f"Encontrados {len(contact_elements)} elementos de contacto")
            for element in contact_elements[:10]:
                print(f"Elemento: {element.get_text(strip=True)[:100]}")
        
        # Buscar por texto que contenga patrones de teléfono o dirección
        phone_pattern = re.compile(r'\+?[0-9\s\-\(\)]{9,}')
        address_pattern = re.compile(r'[A-Za-zÀ-ÿ\s]+,\s*\d+')
        
        # Buscar en todo el texto de la página
        phones = phone_pattern.findall(page_text)
        addresses = address_pattern.findall(page_text)
        
        print(f"Encontrados {len(phones)} posibles teléfonos")
        print(f"Encontrados {len(addresses)} posibles direcciones")
        
        # Buscar elementos que parezcan tarjetas de colegiados
        colegiado_cards = soup.find_all(['div', 'article', 'section'], 
                                       class_=re.compile(r'card|item|colegiado|profesional', re.I))
        
        if not colegiado_cards:
            # Buscar por estructura más genérica
            colegiado_cards = soup.find_all(['div', 'article'], 
                                          style=re.compile(r'border|padding|margin'))
        
        print(f"Encontradas {len(colegiado_cards)} posibles tarjetas de colegiados")
        
        for i, card in enumerate(colegiado_cards[:5]):
            print(f"\nTarjeta {i+1}:")
            print(f"Clases: {card.get('class', [])}")
            print(f"Texto: {card.get_text(strip=True)[:200]}")
    
    # Buscar en el HTML por URLs de API
    print("\nIntentando encontrar endpoints de API...")
    
    api_links = soup.find_all('a', href=re.compile(r'api|json|data'))
    if api_links:
        print(f"Encontrados {len(api_links)} enlaces de API")
        for link in api_links:
            print(f"API link: {link.get('href')}")
    
    # Buscar por formularios o elementos que hagan requests AJAX
    forms = soup.find_all('form')
    if forms:
        print(f"Encontrados {len(forms)} formularios")
        for form in forms:
            action = form.get('action', '')
            method = form.get('method', 'GET')
            print(f"Formulario: {method} {action}")
    
    # Como fallback, intentamos extraer cualquier información que parezca de colegiados
    print("\nExtrayendo información disponible...")
    
    # Buscar por patrones de texto que indiquen información de colegiados
    colegiado_patterns = [
        r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+',  # Nombres
        r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+\d+',  # Direcciones
        r'\+?[0-9\s\-\(\)]{9,}',  # Teléfonos
    ]
    
    for pattern in colegiado_patterns:
        matches = re.findall(pattern, page_text)
        if matches:
            print(f"Patrón '{pattern}': {len(matches)} coincidencias")
            for match in matches[:5]:
                print(f"  - {match}")
    
    return colegiados

def main():
    """Función principal"""
    url = "https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/"
    
    print("Iniciando scraping del directorio de colegiados...")
    print(f"URL: {url}")
    
    # Obtener el contenido de la página
    html_content = get_page_content(url)
    if not html_content:
        print("No se pudo obtener el contenido de la página")
        return
    
    print("Contenido de la página obtenido exitosamente")
    print(f"Tamaño del contenido: {len(html_content)} caracteres")
    
    # Extraer datos de colegiados
    colegiados = extract_colegiados_data(html_content)
    
    if colegiados:
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"\nDatos guardados en {output_file}")
        print(f"Total de colegiados extraídos: {len(colegiados)}")
    else:
        print("\nNo se pudieron extraer datos de colegiados")
        print("Revisa la estructura de la página o ejecuta el script en modo debug")

if __name__ == "__main__":
    main()
