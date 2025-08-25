#!/usr/bin/env python3
"""
Scraper simple para el directorio de colegiados de CAFBL
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import json

def get_page_content():
    """Obtiene el contenido de la página principal"""
    url = "https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/"
    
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

def extract_colegiados_from_html(html_content):
    """Extrae los datos de colegiados del HTML"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    print("Analizando el HTML de la página...")
    
    # 1. Buscar en scripts que contengan datos
    scripts = soup.find_all('script')
    for i, script in enumerate(scripts):
        if script.string and 'colegiados' in script.string.lower():
            print(f"Script {i+1} contiene 'colegiados'")
            # Aquí podrías extraer datos del script
    
    # 2. Buscar elementos con información de colegiados
    print("\nBuscando elementos con información de colegiados...")
    
    # Buscar por clases específicas
    relevant_classes = ['colegiado', 'profesional', 'directorio', 'card', 'item']
    for class_name in relevant_classes:
        elements = soup.find_all(class_=re.compile(class_name, re.I))
        if elements:
            print(f"Clase '{class_name}': {len(elements)} elementos")
    
    # 3. Buscar por patrones de texto
    print("\nBuscando por patrones de texto...")
    
    page_text = soup.get_text()
    
    # Patrones para encontrar información
    patterns = {
        'nombres': r'([A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)',
        'telefonos': r'(\+?[0-9\s\-\(\)]{9,})',
        'direcciones': r'([A-ZÀ-ÿ][a-zÀ-ÿ\s]+,\s*\d+)',
        'emails': r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
        'poblaciones': r'(?:en|de)\s+([A-ZÀ-ÿ][a-zÀ-ÿ\s]+)'
    }
    
    found_data = {}
    for pattern_name, pattern in patterns.items():
        matches = re.findall(pattern, page_text)
        if matches:
            found_data[pattern_name] = matches
            print(f"{pattern_name.capitalize()}: {len(matches)} encontrados")
            # Mostrar algunos ejemplos
            for match in matches[:5]:
                print(f"  - {match}")
    
    # 4. Buscar elementos que parezcan tarjetas de colegiados
    print("\nBuscando tarjetas de colegiados...")
    
    # Buscar por estructura de grid o lista
    grid_elements = soup.find_all(['div', 'section'], class_=re.compile(r'grid|list|container|row', re.I))
    if grid_elements:
        print(f"Elementos de grid encontrados: {len(grid_elements)}")
        
        for grid in grid_elements:
            # Buscar elementos hijos que podrían ser colegiados
            items = grid.find_all(['div', 'article'], recursive=False)
            if items:
                print(f"  Grid tiene {len(items)} elementos hijos")
                
                for item in items[:3]:  # Solo los primeros 3 para debug
                    item_text = item.get_text(strip=True)
                    if len(item_text) > 50:  # Solo elementos con suficiente texto
                        print(f"    Item: {item_text[:100]}...")
                        
                        # Intentar extraer información del item
                        colegiado = extract_colegiado_from_item(item)
                        if colegiado:
                            colegiados.append(colegiado)
    
    # 5. Buscar por atributos data-* que puedan contener información
    print("\nBuscando atributos data-*...")
    
    data_elements = soup.find_all(attrs={"data-": True})
    if data_elements:
        print(f"Elementos con atributos data-: {len(data_elements)}")
        
        for elem in data_elements[:5]:
            data_attrs = {k: v for k, v in elem.attrs.items() if k.startswith('data-')}
            if data_attrs:
                print(f"  {elem.name}: {data_attrs}")
    
    # 6. Buscar formularios de búsqueda y sus campos
    print("\nAnalizando formularios de búsqueda...")
    
    forms = soup.find_all('form')
    for form in forms:
        action = form.get('action', '')
        method = form.get('method', 'GET')
        print(f"Formulario: {method} {action}")
        
        inputs = form.find_all('input')
        for inp in inputs:
            name = inp.get('name', '')
            type_attr = inp.get('type', '')
            placeholder = inp.get('placeholder', '')
            if name or placeholder:
                print(f"  Input: {type_attr} - {name} - {placeholder}")
    
    return colegiados

def extract_colegiado_from_item(item):
    """Extrae información de un item de colegiado"""
    text = item.get_text(strip=True)
    
    # Patrones para extraer información
    nombre_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)'
    telefono_pattern = r'(\+?[0-9\s\-\(\)]{9,})'
    direccion_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s]+,\s*\d+)'
    email_pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    
    nombre = re.search(nombre_pattern, text)
    telefono = re.search(telefono_pattern, text)
    direccion = re.search(direccion_pattern, text)
    email = re.search(email_pattern, text)
    
    if nombre or telefono or direccion or email:
        return {
            'nombre': nombre.group(1) if nombre else 'N/A',
            'telefono': telefono.group(1) if telefono else 'N/A',
            'direccion': direccion.group(1) if direccion else 'N/A',
            'email': email.group(1) if email else 'N/A',
            'texto_completo': text[:200]
        }
    
    return None

def main():
    """Función principal"""
    print("Iniciando scraping simple del directorio de colegiados...")
    
    # Obtener el contenido de la página
    html_content = get_page_content()
    if not html_content:
        print("No se pudo obtener el contenido de la página")
        return
    
    print("Contenido de la página obtenido exitosamente")
    print(f"Tamaño del contenido: {len(html_content)} caracteres")
    
    # Extraer datos de colegiados
    colegiados = extract_colegiados_from_html(html_content)
    
    if colegiados:
        print(f"\nSe encontraron {len(colegiados)} colegiados")
        
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl_simple.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Datos guardados en {output_file}")
        
        # Mostrar algunos ejemplos
        print("\nPrimeros 5 colegiados:")
        print(df.head().to_string(index=False))
        
    else:
        print("\nNo se pudieron extraer datos de colegiados")
        print("La página puede requerir JavaScript para cargar los datos dinámicamente")

if __name__ == "__main__":
    main()
