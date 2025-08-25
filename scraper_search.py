#!/usr/bin/env python3
"""
Scraper que simula búsquedas para obtener datos de colegiados de CAFBL
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import json

def search_colegiados():
    """Simula búsquedas para obtener todos los colegiados"""
    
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
    
    # Parámetros de búsqueda - probar diferentes combinaciones
    search_params = [
        {'s': '', 'e_search_props': ''},  # Búsqueda vacía para obtener todos
        {'s': 'a', 'e_search_props': ''},  # Búsqueda por letra 'a'
        {'s': 'b', 'e_search_props': ''},  # Búsqueda por letra 'b'
        {'s': 'c', 'e_search_props': ''},  # Búsqueda por letra 'c'
    ]
    
    for params in search_params:
        print(f"Buscando con parámetros: {params}")
        
        try:
            response = requests.get(search_url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            print(f"Respuesta recibida: {len(response.text)} caracteres")
            
            # Extraer colegiados de esta página
            page_colegiados = extract_colegiados_from_search_page(response.text)
            if page_colegiados:
                colegiados.extend(page_colegiados)
                print(f"Encontrados {len(page_colegiados)} colegiados en esta búsqueda")
            
            # Buscar enlaces de paginación para obtener más resultados
            pagination_colegiados = get_colegiados_from_pagination(response.text, base_url, headers)
            if pagination_colegiados:
                colegiados.extend(pagination_colegiados)
                print(f"Encontrados {len(pagination_colegiados)} colegiados adicionales en paginación")
            
            # Pausa entre requests para ser respetuoso
            time.sleep(2)
            
        except requests.RequestException as e:
            print(f"Error en la búsqueda: {e}")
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

def extract_colegiados_from_search_page(html_content):
    """Extrae colegiados de una página de resultados de búsqueda"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar elementos que contengan información de colegiados
    # Basándome en la imagen, busco elementos con nombres, teléfonos y direcciones
    
    # Buscar por estructura de resultados
    result_elements = soup.find_all(['div', 'article', 'section'], 
                                  class_=re.compile(r'result|item|colegiado|profesional', re.I))
    
    if not result_elements:
        # Buscar por elementos que contengan información de contacto
        result_elements = soup.find_all(['div', 'article'], 
                                      string=re.compile(r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+'))
    
    print(f"Encontrados {len(result_elements)} posibles elementos de resultados")
    
    for element in result_elements:
        colegiado = extract_colegiado_info(element)
        if colegiado:
            colegiados.append(colegiado)
    
    # Si no encontramos nada por estructura, buscar por patrones de texto
    if not colegiados:
        colegiados = extract_colegiados_by_patterns(html_content)
    
    return colegiados

def extract_colegiados_by_patterns(html_content):
    """Extrae colegiados usando patrones de texto"""
    colegiados = []
    
    # Patrones basados en la estructura vista en la imagen
    # Buscar nombres seguidos de teléfonos y direcciones
    
    # Patrón: Nombre, teléfono, dirección
    pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)[^0-9]*?(\+?[0-9\s\-\(\)]{9,})[^A-Z]*?([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona)[^0-9]*)'
    
    matches = re.findall(pattern, html_content, re.DOTALL)
    
    for match in matches:
        nombre = match[0].strip()
        telefono = match[1].strip()
        direccion = match[2].strip()
        
        if nombre and telefono and direccion:
            colegiados.append({
                'nombre': nombre,
                'telefono': telefono,
                'direccion': direccion,
                'email': 'N/A'
            })
    
    return colegiados

def extract_colegiado_info(element):
    """Extrae información de un elemento de colegiado"""
    text = element.get_text(strip=True)
    
    # Patrones para extraer información
    nombre_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)'
    telefono_pattern = r'(\+?[0-9\s\-\(\)]{9,})'
    direccion_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona)[^0-9]*)'
    email_pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    
    nombre = re.search(nombre_pattern, text)
    telefono = re.search(telefono_pattern, text)
    direccion = re.search(direccion_pattern, text)
    email = re.search(email_pattern, text)
    
    if nombre and (telefono or direccion):
        return {
            'nombre': nombre.group(1).strip(),
            'telefono': telefono.group(1).strip() if telefono else 'N/A',
            'direccion': direccion.group(1).strip() if direccion else 'N/A',
            'email': email.group(1).strip() if email else 'N/A'
        }
    
    return None

def get_colegiados_from_pagination(html_content, base_url, headers):
    """Obtiene colegiados de páginas adicionales"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar enlaces de paginación
    pagination_links = soup.find_all('a', href=re.compile(r'page|paged|pagina', re.I))
    
    if not pagination_links:
        # Buscar números de página
        pagination_links = soup.find_all('a', string=re.compile(r'^\d+$'))
    
    print(f"Encontrados {len(pagination_links)} enlaces de paginación")
    
    # Obtener colegiados de las primeras 5 páginas adicionales
    for link in pagination_links[:5]:
        href = link.get('href')
        if href:
            page_url = href if href.startswith('http') else base_url + href
            
            try:
                print(f"Obteniendo página: {page_url}")
                response = requests.get(page_url, headers=headers, timeout=30)
                response.raise_for_status()
                
                page_colegiados = extract_colegiados_from_search_page(response.text)
                if page_colegiados:
                    colegiados.extend(page_colegiados)
                    print(f"Encontrados {len(page_colegiados)} colegiados en esta página")
                
                time.sleep(1)  # Pausa entre requests
                
            except requests.RequestException as e:
                print(f"Error obteniendo página {page_url}: {e}")
                continue
    
    return colegiados

def main():
    """Función principal"""
    print("Iniciando scraping del directorio de colegiados via búsquedas...")
    
    # Buscar colegiados
    colegiados = search_colegiados()
    
    if colegiados:
        print(f"\nTotal de colegiados encontrados: {len(colegiados)}")
        
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl_search.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Datos guardados en {output_file}")
        
        # Mostrar algunos ejemplos
        print("\nPrimeros 10 colegiados:")
        print(df.head(10).to_string(index=False))
        
        # Estadísticas
        print(f"\nEstadísticas:")
        print(f"- Con teléfono: {len(df[df['telefono'] != 'N/A'])}")
        print(f"- Con dirección: {len(df[df['direccion'] != 'N/A'])}")
        print(f"- Con email: {len(df[df['email'] != 'N/A'])}")
        
    else:
        print("No se pudieron extraer datos de colegiados")

if __name__ == "__main__":
    main()
