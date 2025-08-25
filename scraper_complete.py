#!/usr/bin/env python3
"""
Scraper completo para el directorio de colegiados de CAFBL
Usa todos los filtros disponibles para obtener el directorio completo
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import json
from urllib.parse import urlencode

def get_complete_directory():
    """Obtiene el directorio completo usando todos los filtros disponibles"""
    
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
    
    # 1. Búsqueda por provincias y ciudades importantes de Cataluña
    provincias = [
        'Barcelona', 'Lleida', 'Girona', 'Tarragona',
        'Hospitalet de Llobregat', 'Badalona', 'Terrassa', 'Sabadell',
        'Mataró', 'Santa Coloma de Gramenet', 'Cornellà de Llobregat',
        'Sant Boi de Llobregat', 'Rubí', 'Manresa', 'Vilanova i la Geltrú',
        'Viladecans', 'Castelldefels', 'Gavà', 'Esplugues de Llobregat',
        'Sant Cugat del Vallès', 'Vic', 'Igualada', 'Granollers',
        'Reus', 'Cambrils', 'Salou', 'Tortosa', 'Amposta',
        'Figueres', 'Olot', 'Blanes', 'Lloret de Mar', 'Tossa de Mar'
    ]
    
    # 2. Solo las dos categorías que necesitas
    categorias = [
        {'ejerciente': '1'},  # Ejerciente
        {'agente_inmobiliario': '1'},  # Agente Inmobiliario de Cataluña
    ]
    
    # 3. Búsqueda por letras del alfabeto
    letras = ['', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z']
    
    print("Iniciando búsqueda completa del directorio...")
    print(f"Provincias/ciudades: {len(provincias)}")
    print(f"Categorías: {len(categorias)} (Ejerciente + Agente Inmobiliario)")
    print(f"Letras: {len(letras)}")
    
    total_searches = len(provincias) * len(categorias) * len(letras)
    current_search = 0
    
    for provincia in provincias:
        print(f"\n=== BUSCANDO EN: {provincia} ===")
        
        for categoria in categorias:
            categoria_nombre = list(categoria.keys())[0]
            print(f"\n--- Categoría: {categoria_nombre} ---")
            
            for letra in letras:
                current_search += 1
                print(f"Búsqueda {current_search}/{total_searches}: Lugar={provincia}, Categoría={categoria_nombre}, Letra='{letra}'")
                
                # Construir parámetros de búsqueda
                params = {
                    's': letra,
                    'e_search_props': '',
                    'provincia': provincia,
                    **categoria
                }
                
                try:
                    response = requests.get(search_url, headers=headers, params=params, timeout=30)
                    response.raise_for_status()
                    
                    # Extraer colegiados de esta página
                    page_colegiados = extract_colegiados_complete(response.text, provincia, categoria_nombre)
                    if page_colegiados:
                        colegiados.extend(page_colegiados)
                        print(f"  Encontrados {len(page_colegiados)} colegiados")
                    
                    # Buscar en paginación para obtener más resultados
                    pagination_colegiados = get_pagination_complete(response.text, base_url, headers, provincia, categoria_nombre)
                    if pagination_colegiados:
                        colegiados.extend(pagination_colegiados)
                        print(f"  Encontrados {len(pagination_colegiados)} colegiados adicionales en paginación")
                    
                    # Pausa entre requests
                    time.sleep(1)
                    
                except requests.RequestException as e:
                    print(f"  Error en la búsqueda: {e}")
                    continue
    
    # Eliminar duplicados
    unique_colegiados = remove_duplicates(colegiados)
    
    print(f"\n=== RESUMEN FINAL ===")
    print(f"Total de colegiados encontrados: {len(colegiados)}")
    print(f"Total de colegiados únicos: {len(unique_colegiados)}")
    
    return unique_colegiados

def extract_colegiados_complete(html_content, provincia, categoria):
    """Extrae colegiados con información completa"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar elementos que contengan información de colegiados
    # Usar múltiples estrategias de búsqueda
    
    # 1. Buscar por estructura específica
    result_elements = soup.find_all(['div', 'article', 'section'], 
                                  class_=re.compile(r'result|item|colegiado|profesional|listing', re.I))
    
    if result_elements:
        print(f"    Encontrados {len(result_elements)} elementos de resultados")
        
        for element in result_elements:
            colegiado = extract_colegiado_complete(element, provincia, categoria)
            if colegiado:
                colegiados.append(colegiado)
    
    # 2. Si no encontramos nada, buscar por patrones de texto
    if not colegiados:
        colegiados = extract_by_text_patterns_complete(html_content, provincia, categoria)
    
    # 3. Buscar en elementos padre
    if not colegiados:
        colegiados = extract_from_parent_elements_complete(soup, provincia, categoria)
    
    return colegiados

def extract_colegiado_complete(element, provincia, categoria):
    """Extrae información completa de un colegiado"""
    # Obtener el contexto completo del elemento
    parent = element.parent
    if not parent:
        return None
    
    context_text = parent.get_text(strip=True)
    
    # Extraer información usando patrones mejorados
    nombre = extract_nombre_complete(context_text)
    telefono = extract_telefono_complete(context_text)
    direccion = extract_direccion_complete(context_text)
    email = extract_email_complete(context_text)
    codigo_postal = extract_codigo_postal(context_text)
    
    if nombre and (telefono or direccion):
        return {
            'nombre': nombre,
            'telefono': telefono,
            'direccion': direccion,
            'email': email,
            'codigo_postal': codigo_postal,
            'provincia': provincia,
            'categoria': categoria
        }
    
    return None

def extract_nombre_complete(text):
    """Extrae el nombre del colegiado"""
    # Patrón para nombres españoles/catalanes (más flexible)
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+){1,4})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_telefono_complete(text):
    """Extrae el teléfono"""
    # Patrón para teléfonos españoles (más flexible)
    pattern = r'(\+?[0-9]{9,}|[0-9]{2,3}\s*[0-9]{3}\s*[0-9]{3}|[0-9]{9})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_direccion_complete(text):
    """Extrae la dirección completa"""
    # Patrón más flexible para direcciones
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona|BCN|LLE|GIR|TAR)[^0-9]*?)(?:\s*\([^)]*\))?'
    match = re.search(pattern, text)
    if match:
        direccion = match.group(1).strip()
        # Limpiar la dirección
        direccion = re.sub(r'PathCreated with Sketch\.Ver ficha', '', direccion)
        direccion = re.sub(r'\s+', ' ', direccion)
        return direccion
    return None

def extract_email_complete(text):
    """Extrae el email"""
    pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_codigo_postal(text):
    """Extrae el código postal"""
    pattern = r'(\b[0-9]{5}\b)'
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None

def extract_by_text_patterns_complete(html_content, provincia, categoria):
    """Extrae colegiados usando patrones de texto mejorados"""
    colegiados = []
    
    # Patrón más específico y flexible
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+){1,4})[^0-9]*?(\+?[0-9]{9,}|[0-9]{2,3}\s*[0-9]{3}\s*[0-9]{3}|[0-9]{9})[^A-Z]*?([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona|BCN|LLE|GIR|TAR)[^0-9]*)'
    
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
                'email': 'N/A',
                'codigo_postal': 'N/A',
                'provincia': provincia,
                'categoria': categoria
            })
    
    return colegiados

def extract_from_parent_elements_complete(soup, provincia, categoria):
    """Extrae colegiados desde elementos padre"""
    colegiados = []
    
    # Buscar elementos que contengan información de contacto
    contact_elements = soup.find_all(['div', 'article'], 
                                   class_=re.compile(r'contact|info|details|listing', re.I))
    
    for element in contact_elements:
        text = element.get_text(strip=True)
        
        # Verificar si contiene información de colegiado
        if re.search(r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+', text):
            colegiado = extract_colegiado_complete(element, provincia, categoria)
            if colegiado:
                colegiados.append(colegiado)
    
    return colegiados

def get_pagination_complete(html_content, base_url, headers, provincia, categoria):
    """Obtiene colegiados de páginas adicionales"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar enlaces de paginación
    pagination_links = soup.find_all('a', string=re.compile(r'^\d+$'))
    
    if not pagination_links:
        pagination_links = soup.find_all('a', href=re.compile(r'page|paged', re.I))
    
    if pagination_links:
        print(f"    Encontrados {len(pagination_links)} enlaces de paginación")
        
        # Obtener colegiados de las primeras 15 páginas adicionales
        for link in pagination_links[:15]:
            href = link.get('href')
            if href:
                page_url = href if href.startswith('http') else base_url + href
                
                try:
                    print(f"      Obteniendo página: {page_url}")
                    response = requests.get(page_url, headers=headers, timeout=30)
                    response.raise_for_status()
                    
                    page_colegiados = extract_colegiados_complete(response.text, provincia, categoria)
                    if page_colegiados:
                        colegiados.extend(page_colegiados)
                        print(f"        Encontrados {len(page_colegiados)} colegiados en esta página")
                    
                    time.sleep(1)
                    
                except requests.RequestException as e:
                    print(f"        Error obteniendo página {page_url}: {e}")
                    continue
    
    return colegiados

def remove_duplicates(colegiados):
    """Elimina duplicados basándose en nombre y teléfono"""
    unique_colegiados = []
    seen_keys = set()
    
    for colegiado in colegiados:
        # Crear una clave única basada en nombre y teléfono
        nombre = colegiado.get('nombre', '').lower().strip()
        telefono = colegiado.get('telefono', '').strip()
        
        if nombre and telefono:
            key = f"{nombre}_{telefono}"
        elif nombre:
            key = nombre
        else:
            continue
        
        if key not in seen_keys:
            seen_keys.add(key)
            unique_colegiados.append(colegiado)
    
    return unique_colegiados

def main():
    """Función principal"""
    print("=== SCRAPER COMPLETO DEL DIRECTORIO DE COLEGIADOS CAFBL ===")
    print("Este scraper usará todos los filtros disponibles para obtener el directorio completo")
    print("Incluye: todas las provincias, todas las categorías profesionales, y búsquedas sistemáticas\n")
    
    # Obtener colegiados
    colegiados = get_complete_directory()
    
    if colegiados:
        print(f"\n=== RESULTADOS FINALES ===")
        print(f"Total de colegiados únicos encontrados: {len(colegiados)}")
        
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl_completo.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Datos guardados en {output_file}")
        
        # Mostrar algunos ejemplos
        print("\nPrimeros 20 colegiados:")
        print(df.head(20).to_string(index=False))
        
        # Estadísticas detalladas
        print(f"\n=== ESTADÍSTICAS DETALLADAS ===")
        print(f"- Con teléfono: {len(df[df['telefono'] != 'N/A'])}")
        print(f"- Con dirección: {len(df[df['direccion'] != 'N/A'])}")
        print(f"- Con email: {len(df[df['email'] != 'N/A'])}")
        print(f"- Con código postal: {len(df[df['codigo_postal'] != 'N/A'])}")
        
        # Estadísticas por provincia
        print(f"\n- Por provincia:")
        provincia_counts = df['provincia'].value_counts()
        for provincia, count in provincia_counts.items():
            print(f"  {provincia}: {count}")
        
        # Estadísticas por categoría
        print(f"\n- Por categoría:")
        categoria_counts = df['categoria'].value_counts()
        for categoria, count in categoria_counts.items():
            print(f"  {categoria}: {count}")
        
        # Mostrar algunos colegiados con dirección completa
        with_address = df[df['direccion'] != 'N/A']
        if not with_address.empty:
            print(f"\n=== EJEMPLOS CON DIRECCIÓN COMPLETA ===")
            print(with_address.head(10).to_string(index=False))
        
    else:
        print("No se pudieron extraer datos de colegiados")

if __name__ == "__main__":
    main()
