#!/usr/bin/env python3
"""
Scraper para el directorio de colegiados de CAFBL usando JetEngine API
"""

import requests
import json
import pandas as pd
import time
from urllib.parse import urljoin

def get_colegiados_from_api():
    """Obtiene los datos de colegiados usando la API de JetEngine"""
    
    base_url = "https://www.cafbl.cat"
    ajax_url = f"{base_url}/wp-admin/admin-ajax.php"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Content-Type': 'application/x-www-form-urlencoded',
        'X-Requested-With': 'XMLHttpRequest',
        'Referer': 'https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/',
        'Origin': 'https://www.cafbl.cat'
    }
    
    # Parámetros para la búsqueda AJAX
    data = {
        'action': 'jet_engine_ajax_get_listing',
        'query': '',
        'props': {
            'post_status': 'publish',
            'posts_per_page': 1000,  # Intentar obtener todos
            'paged': 1,
            'orderby': 'title',
            'order': 'ASC'
        },
        'listing_id': '97477',  # ID del listing de colegiados
        'isEditMode': False,
        'element_id': '97477'
    }
    
    colegiados = []
    
    try:
        print("Enviando request a la API de JetEngine...")
        
        response = requests.post(ajax_url, headers=headers, data={'data': json.dumps(data)})
        response.raise_for_status()
        
        print(f"Respuesta recibida: {len(response.text)} caracteres")
        print(f"Status code: {response.status_code}")
        
        # Intentar parsear la respuesta
        try:
            result = response.json()
            print("Respuesta JSON parseada exitosamente")
            print(f"Claves en la respuesta: {list(result.keys()) if isinstance(result, dict) else 'No es un dict'}")
            
            if isinstance(result, dict):
                # Buscar datos en diferentes ubicaciones posibles
                if 'data' in result:
                    print("Datos encontrados en 'data'")
                    colegiados = extract_colegiados_from_data(result['data'])
                elif 'html' in result:
                    print("Datos encontrados en 'html'")
                    colegiados = extract_colegiados_from_html(result['html'])
                elif 'posts' in result:
                    print("Datos encontrados en 'posts'")
                    colegiados = extract_colegiados_from_posts(result['posts'])
                else:
                    print("Estructura de respuesta no reconocida")
                    print(f"Contenido completo: {json.dumps(result, indent=2, ensure_ascii=False)[:1000]}")
            
        except json.JSONDecodeError as e:
            print(f"Error al parsear JSON: {e}")
            print(f"Respuesta recibida: {response.text[:500]}")
            
            # Si no es JSON, intentar extraer datos del HTML
            if 'html' in response.text.lower():
                colegiados = extract_colegiados_from_html(response.text)
    
    except requests.RequestException as e:
        print(f"Error en la request: {e}")
    
    return colegiados

def extract_colegiados_from_data(data):
    """Extrae colegiados de la estructura 'data'"""
    colegiados = []
    
    if isinstance(data, list):
        for item in data:
            colegiado = extract_colegiado_info(item)
            if colegiado:
                colegiados.append(colegiado)
    elif isinstance(data, dict):
        colegiado = extract_colegiado_info(data)
        if colegiado:
            colegiados.append(colegiado)
    
    return colegiados

def extract_colegiados_from_posts(posts):
    """Extrae colegiados de la estructura 'posts'"""
    colegiados = []
    
    if isinstance(posts, list):
        for post in posts:
            colegiado = {
                'nombre': post.get('title', {}).get('rendered', 'N/A'),
                'direccion': post.get('meta', {}).get('direccion', 'N/A'),
                'telefono': post.get('meta', {}).get('telefono', 'N/A'),
                'email': post.get('meta', {}).get('email', 'N/A'),
                'poblacion': post.get('meta', {}).get('poblacion', 'N/A'),
                'provincia': post.get('meta', {}).get('provincia', 'N/A')
            }
            colegiados.append(colegiado)
    
    return colegiados

def extract_colegiados_from_html(html_content):
    """Extrae colegiados del HTML de respuesta"""
    from bs4 import BeautifulSoup
    import re
    
    colegiados = []
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Buscar elementos que contengan información de colegiados
    colegiado_elements = soup.find_all(['div', 'article'], class_=re.compile(r'colegiado|profesional|item', re.I))
    
    if not colegiado_elements:
        # Buscar por estructura más genérica
        colegiado_elements = soup.find_all(['div', 'article'])
    
    print(f"Encontrados {len(colegiado_elements)} elementos de colegiados")
    
    for element in colegiado_elements:
        colegiado = extract_colegiado_from_element(element)
        if colegiado:
            colegiados.append(colegiado)
    
    return colegiados

def extract_colegiado_from_element(element):
    """Extrae información de un elemento HTML de colegiado"""
    import re
    
    text = element.get_text(strip=True)
    
    # Patrones para extraer información
    nombre_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)'
    telefono_pattern = r'(\+?[0-9\s\-\(\)]{9,})'
    direccion_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s]+,\s*\d+)'
    
    nombre = re.search(nombre_pattern, text)
    telefono = re.search(telefono_pattern, text)
    direccion = re.search(direccion_pattern, text)
    
    if nombre or telefono or direccion:
        return {
            'nombre': nombre.group(1) if nombre else 'N/A',
            'telefono': telefono.group(1) if telefono else 'N/A',
            'direccion': direccion.group(1) if direccion else 'N/A',
            'texto_completo': text[:200]
        }
    
    return None

def extract_colegiado_info(item):
    """Extrae información de un item de colegiado"""
    if isinstance(item, dict):
        return {
            'nombre': item.get('title', item.get('name', 'N/A')),
            'direccion': item.get('direccion', item.get('address', 'N/A')),
            'telefono': item.get('telefono', item.get('phone', 'N/A')),
            'email': item.get('email', 'N/A'),
            'poblacion': item.get('poblacion', item.get('city', 'N/A')),
            'provincia': item.get('provincia', item.get('province', 'N/A'))
        }
    return None

def main():
    """Función principal"""
    print("Iniciando scraping del directorio de colegiados via JetEngine API...")
    
    # Obtener datos de la API
    colegiados = get_colegiados_from_api()
    
    if colegiados:
        print(f"\nSe encontraron {len(colegiados)} colegiados")
        
        # Crear DataFrame y guardar CSV
        df = pd.DataFrame(colegiados)
        output_file = "colegiados_cafbl_api.csv"
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Datos guardados en {output_file}")
        
        # Mostrar algunos ejemplos
        print("\nPrimeros 5 colegiados:")
        print(df.head().to_string(index=False))
        
    else:
        print("No se pudieron extraer datos de colegiados")
        print("Intentando método alternativo...")
        
        # Método alternativo: buscar en la página principal
        try_alternative_method()

def try_alternative_method():
    """Método alternativo para extraer datos"""
    print("Intentando método alternativo...")
    
    # Aquí podrías implementar scraping directo del HTML
    # o buscar otros endpoints de la API
    pass

if __name__ == "__main__":
    main()
