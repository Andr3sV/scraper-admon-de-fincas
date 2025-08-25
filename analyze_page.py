#!/usr/bin/env python3
"""
Script para analizar la estructura de la página y encontrar los datos de colegiados
"""

import requests
from bs4 import BeautifulSoup
import re

def analyze_page_structure():
    """Analiza la estructura de la página para encontrar datos de colegiados"""
    url = "https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        html_content = response.text
    except requests.RequestException as e:
        print(f"Error al obtener la página: {e}")
        return
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    print("=== ANÁLISIS DE LA ESTRUCTURA DE LA PÁGINA ===\n")
    
    # 1. Buscar scripts que contengan datos
    print("1. ANALIZANDO SCRIPTS:")
    scripts = soup.find_all('script')
    for i, script in enumerate(scripts):
        if script.string:
            script_content = script.string
            if any(keyword in script_content.lower() for keyword in ['colegiados', 'directorio', 'profesionales', 'data']):
                print(f"Script {i+1} contiene datos relevantes:")
                print(f"  Longitud: {len(script_content)} caracteres")
                print(f"  Primeras 200 chars: {script_content[:200]}")
                print(f"  Últimas 200 chars: {script_content[-200:]}")
                print()
                
                # Buscar patrones JSON
                json_patterns = re.findall(r'\{[^{}]*"[^"]*"[^{}]*\}', script_content)
                if json_patterns:
                    print(f"  Posibles objetos JSON encontrados: {len(json_patterns)}")
                    for j, pattern in enumerate(json_patterns[:3]):
                        print(f"    JSON {j+1}: {pattern[:100]}...")
                print()
    
    # 2. Buscar elementos con clases específicas
    print("2. ELEMENTOS CON CLASES ESPECÍFICAS:")
    relevant_classes = ['colegiado', 'profesional', 'directorio', 'card', 'item', 'resultado']
    for class_name in relevant_classes:
        elements = soup.find_all(class_=re.compile(class_name, re.I))
        if elements:
            print(f"Clase '{class_name}': {len(elements)} elementos")
            for elem in elements[:2]:
                print(f"  - {elem.get_text(strip=True)[:100]}")
    
    # 3. Buscar formularios de búsqueda
    print("\n3. FORMULARIOS DE BÚSQUEDA:")
    forms = soup.find_all('form')
    for form in forms:
        action = form.get('action', '')
        method = form.get('method', 'GET')
        inputs = form.find_all('input')
        print(f"Formulario: {method} {action}")
        for inp in inputs:
            name = inp.get('name', '')
            type_attr = inp.get('type', '')
            placeholder = inp.get('placeholder', '')
            if name or placeholder:
                print(f"  Input: {type_attr} - {name} - {placeholder}")
    
    # 4. Buscar enlaces a APIs o endpoints
    print("\n4. ENLACES Y ENDPOINTS:")
    links = soup.find_all('a', href=True)
    api_links = [link for link in links if any(keyword in link['href'].lower() for keyword in ['api', 'json', 'data', 'search'])]
    if api_links:
        for link in api_links[:5]:
            print(f"Enlace API: {link['href']} - {link.get_text(strip=True)[:50]}")
    
    # 5. Buscar elementos con datos de contacto
    print("\n5. ELEMENTOS CON DATOS DE CONTACTO:")
    contact_patterns = ['tel:', 'mailto:', 'dirección', 'direccion', 'teléfono', 'telefono']
    for pattern in contact_patterns:
        elements = soup.find_all(text=re.compile(pattern, re.I))
        if elements:
            print(f"Patrón '{pattern}': {len(elements)} elementos")
            for elem in elements[:3]:
                parent = elem.parent
                if parent:
                    print(f"  - {parent.get_text(strip=True)[:100]}")
    
    # 6. Buscar por estructura de datos
    print("\n6. ESTRUCTURA DE DATOS:")
    # Buscar elementos que parezcan listas de resultados
    result_containers = soup.find_all(['div', 'section', 'article'], 
                                    class_=re.compile(r'result|list|container|grid', re.I))
    if result_containers:
        print(f"Contenedores de resultados: {len(result_containers)}")
        for container in result_containers[:2]:
            print(f"  Clases: {container.get('class', [])}")
            print(f"  ID: {container.get('id', 'N/A')}")
            print(f"  Texto: {container.get_text(strip=True)[:200]}")
            print()
    
    # 7. Buscar por atributos data-*
    print("7. ATRIBUTOS DATA:")
    data_elements = soup.find_all(attrs={"data-": True})
    if data_elements:
        print(f"Elementos con atributos data-: {len(data_elements)}")
        for elem in data_elements[:5]:
            data_attrs = {k: v for k, v in elem.attrs.items() if k.startswith('data-')}
            if data_attrs:
                print(f"  {elem.name}: {data_attrs}")
    
    print("\n=== FIN DEL ANÁLISIS ===")

if __name__ == "__main__":
    analyze_page_structure()
