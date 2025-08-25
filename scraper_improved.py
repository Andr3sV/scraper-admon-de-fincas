#!/usr/bin/env python3
"""
Scraper mejorado para el directorio de colegiados de CAFBL
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import json

def get_colegiados_improved():
    """Obtiene los datos de colegiados con mejor extracción de direcciones"""
    
    base_url = "https://www.cafbl.cat"
    search_url = f"{base_url}/es/"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    colegiados = []
    
    # Hacer búsquedas más específicas para obtener mejores resultados
    search_queries = ['', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z']
    
    for query in search_queries:
        print(f"Buscando colegiados que empiecen con: '{query}'")
        
        params = {'s': query, 'e_search_props': ''}
        
        try:
            response = requests.get(search_url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            # Extraer colegiados de esta página
            page_colegiados = extract_colegiados_improved(response.text)
            if page_colegiados:
                colegiados.extend(page_colegiados)
                print(f"Encontrados {len(page_colegiados)} colegiados")
            
            # Buscar en paginación
            pagination_colegiados = get_pagination_colegiados(response.text, base_url, headers)
            if pagination_colegiados:
                colegiados.extend(pagination_colegiados)
                print(f"Encontrados {len(pagination_colegiados)} colegiados adicionales en paginación")
            
            time.sleep(1)  # Pausa entre requests
            
        except requests.RequestException as e:
            print(f"Error en la búsqueda '{query}': {e}")
            continue
    
    # Eliminar duplicados
    unique_colegiados = []
    seen_names = set()
    
    for colegiado in colegiados:
        name_key = colegiado.get('nombre', '').lower().strip()
        if name_key and name_key not in seen_names:
            seen_names.add(name_key)
            unique_colegiados.append(colegiado)
    
    print(f"\nTotal de colegiados únicos encontrados: {len(unique_colegiados)}")
    
    return unique_colegiados

def extract_colegiados_improved(html_content):
    """Extrae colegiados con mejor precisión"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar elementos que contengan información de colegiados
    # Buscar por estructura más específica
    
    # 1. Buscar elementos con nombres de personas
    name_elements = soup.find_all(['div', 'article', 'section'], 
                                 string=re.compile(r'^[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+'))
    
    if name_elements:
        print(f"Encontrados {len(name_elements)} elementos con nombres")
        
        for element in name_elements:
            colegiado = extract_colegiado_detailed(element)
            if colegiado:
                colegiados.append(colegiado)
    
    # 2. Si no encontramos nada, buscar por patrones de texto
    if not colegiados:
        colegiados = extract_by_text_patterns(html_content)
    
    # 3. Buscar en elementos padre que contengan información completa
    if not colegiados:
        colegiados = extract_from_parent_elements(soup)
    
    return colegiados

def extract_colegiado_detailed(element):
    """Extrae información detallada de un elemento de colegiado"""
    # Obtener el texto del elemento y sus elementos hermanos
    parent = element.parent
    if not parent:
        return None
    
    # Buscar en el contexto del padre
    context_text = parent.get_text(strip=True)
    
    # Extraer información usando patrones mejorados
    nombre = extract_nombre(context_text)
    telefono = extract_telefono(context_text)
    direccion = extract_direccion(context_text)
    email = extract_email(context_text)
    
    if nombre and (telefono or direccion):
        return {
            'nombre': nombre,
            'telefono': telefono,
            'direccion': direccion,
            'email': email
        }
    
    return None

def extract_nombre(text):
    """Extrae el nombre del colegiado"""
    # Patrón para nombres españoles/catalanes
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+){1,3})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_telefono(text):
    """Extrae el teléfono"""
    # Patrón para teléfonos españoles
    pattern = r'(\+?[0-9]{9,}|[0-9]{2,3}\s*[0-9]{3}\s*[0-9]{3})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_direccion(text):
    """Extrae la dirección"""
    # Patrón para direcciones españolas
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona)[^0-9]*?)(?:\s*\([^)]*\))?'
    match = re.search(pattern, text)
    if match:
        direccion = match.group(1).strip()
        # Limpiar la dirección
        direccion = re.sub(r'PathCreated with Sketch\.Ver ficha', '', direccion)
        direccion = re.sub(r'\s+', ' ', direccion)
        return direccion
    return None

def extract_email(text):
    """Extrae el email"""
    pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_by_text_patterns(html_content):
    """Extrae colegiados usando patrones de texto mejorados"""
    colegiados = []
    
    # Patrón más específico: nombre + teléfono + dirección
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+){1,3})[^0-9]*?(\+?[0-9]{9,}|[0-9]{2,3}\s*[0-9]{3}\s*[0-9]{3})[^A-Z]*?([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona)[^0-9]*)'
    
    matches = re.findall(pattern, html_content, re.DOTALL)
    
    for match in matches:
        nombre = match[0].strip()
        telefono = match[1].strip()
        direccion = match[2].strip()
        
        # Limpiar la dirección
        direccion = re.sub(r'PathCreated with Sketch\.Ver ficha', '', direccion)
        direccion = re.sub(r'\s+', ' ', direccion)
        
        if nombre and telefono and direccion:
            colegiados.append({
                'nombre': nombre,
                'telefono': telefono,
                'direccion': direccion,
                'email': 'N/A'
            })
    
    return colegiados

def extract_from_parent_elements(soup):
    """Extrae colegiados desde elementos padre"""
    colegiados = []
    
    # Buscar elementos que contengan información de contacto
    contact_elements = soup.find_all(['div', 'article'], 
                                   class_=re.compile(r'contact|info|details', re.I))
    
    for element in contact_elements:
        text = element.get_text(strip=True)
        
        # Verificar si contiene información de colegiado
        if re.search(r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+', text):
            colegiado = extract_colegiado_detailed(element)
            if colegiado:
                colegiados.append(colegiado)
    
    return colegiados

def get_pagination_colegiados(html_content, base_url, headers):
    """Obtiene colegiados de páginas adicionales"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar enlaces de paginación
    pagination_links = soup.find_all('a', string=re.compile(r'^\d+$'))
    
    if not pagination_links:
        pagination_links = soup.find_all('a', href=re.compile(r'page|paged', re.I))
    
    print(f"Encontrados {len(pagination_links)} enlaces de paginación")
    
    # Obtener colegiados de las primeras 10 páginas adicionales
    for link in pagination_links[:10]:
        href = link.get('href')
        if href:
            page_url = href if href.startswith('http') else base_url + href
            
            try:
                print(f"Obteniendo página: {page_url}")
                response = requests.get(page_url, headers=headers, timeout=30)
                response.raise_for_status()
                
                page_colegiados = extract_colegiados_improved(response.text)
                if page_colegiados:
                    colegiados.extend(page_colegiados)
                    print(f"Encontrados {len(page_colegiados)} colegiados en esta página")
                
                time.sleep(1)
                
            except requests.RequestException as e:
                print(f"Error obteniendo página {page_url}: {e}")
                continue
    
    return colegiados

def main():
    """Función principal"""
    print("Iniciando scraping mejorado del directorio de colegiados...")
    
    # Obtener colegiados
    colegiados = get_colegiados_improved()
    
    if colegiados:
        print(f"\nTotal de colegiados encontrados: {len(colegiados)}")
        
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl_improved.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Datos guardados en {output_file}")
        
        # Mostrar algunos ejemplos
        print("\nPrimeros 15 colegiados:")
        print(df.head(15).to_string(index=False))
        
        # Estadísticas
        print(f"\nEstadísticas:")
        print(f"- Con teléfono: {len(df[df['telefono'] != 'N/A'])}")
        print(f"- Con dirección: {len(df[df['direccion'] != 'N/A'])}")
        print(f"- Con email: {len(df[df['email'] != 'N/A'])}")
        
        # Mostrar algunos colegiados con dirección completa
        with_address = df[df['direccion'] != 'N/A']
        if not with_address.empty:
            print(f"\nEjemplos de colegiados con dirección completa:")
            print(with_address.head(5).to_string(index=False))
        
    else:
        print("No se pudieron extraer datos de colegiados")

if __name__ == "__main__":
    main()
