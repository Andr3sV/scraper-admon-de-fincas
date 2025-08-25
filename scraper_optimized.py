#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper optimizado para CAFBL - Solo provincias principales
Guarda datos progresivamente para evitar pérdidas
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
from datetime import datetime

def get_page_content(url, headers=None):
    """Obtiene el contenido de una página"""
    if headers is None:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"Error al obtener {url}: {e}")
        return None

def search_colegiados_provincia(provincia, categoria, letra, headers):
    """Busca colegiados en una provincia específica con letra"""
    base_url = "https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/"
    
    # Parámetros de búsqueda
    params = {
        'search': letra,
        'provincia': provincia,
        'categoria': categoria
    }
    
    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"Error en búsqueda {provincia}-{categoria}-{letra}: {e}")
        return None

def extract_colegiados_from_page(html_content, provincia, categoria):
    """Extrae colegiados de una página de resultados"""
    if not html_content:
        return []
    
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar elementos que contengan información de colegiados
    elementos = soup.find_all(['div', 'article', 'li'], class_=re.compile(r'(colegiado|profesional|directorio|card|item|resultado)', re.I))
    
    if not elementos:
        # Buscar por patrones de texto si no hay elementos específicos
        return extract_by_text_patterns(html_content, provincia, categoria)
    
    for elemento in elementos:
        colegiado = extract_colegiado_info(elemento, provincia, categoria)
        if colegiado:
            colegiados.append(colegiado)
    
    return colegiados

def extract_by_text_patterns(html_content, provincia, categoria):
    """Extrae colegiados usando patrones de texto"""
    colegiados = []
    
    # Patrón para encontrar nombre, teléfono y dirección
    pattern = r'([A-ZÁÉÍÓÚÑ][a-záéíóúñ\s]+(?:[A-ZÁÉÍÓÚÑ][a-záéíóúñ\s]+)*)\s*(?:Tel[:\s]*|Telf[:\s]*|T[:\s]*|Teléfono[:\s]*)?(\+?[0-9\s\-\(\)]{9,15})\s*(?:Dir[:\s]*|Dirección[:\s]*|D[:\s]*)?([^0-9\n\r]{10,100})'
    
    matches = re.finditer(pattern, html_content, re.MULTILINE | re.IGNORECASE)
    
    for match in matches:
        nombre = match.group(1).strip()
        telefono = match.group(2).strip()
        direccion = match.group(3).strip()
        
        if len(nombre) > 3 and len(telefono) >= 9:
            colegiados.append({
                'nombre': nombre,
                'telefono': telefono,
                'direccion': direccion,
                'email': '',
                'codigo_postal': '',
                'provincia': provincia,
                'categoria': categoria
            })
    
    return colegiados

def extract_colegiado_info(elemento, provincia, categoria):
    """Extrae información de un colegiado individual"""
    texto = elemento.get_text()
    
    # Extraer nombre (buscar texto que parezca un nombre)
    nombre = extract_nombre(texto)
    if not nombre:
        return None
    
    # Extraer teléfono
    telefono = extract_telefono(texto)
    if not telefono:
        return None
    
    # Extraer dirección
    direccion = extract_direccion(texto)
    
    # Extraer email
    email = extract_email(texto)
    
    # Extraer código postal
    codigo_postal = extract_codigo_postal(texto)
    
    return {
        'nombre': nombre,
        'telefono': telefono,
        'direccion': direccion,
        'email': email,
        'codigo_postal': codigo_postal,
        'provincia': provincia,
        'categoria': categoria
    }

def extract_nombre(texto):
    """Extrae nombre del texto"""
    # Buscar patrones de nombres (mayúscula inicial, seguida de minúsculas)
    pattern = r'([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,4})'
    match = re.search(pattern, texto)
    if match:
        nombre = match.group(1).strip()
        # Filtrar nombres muy cortos o que parezcan navegación
        if len(nombre) > 5 and len(nombre) < 100 and not any(palabra in nombre.lower() for palabra in ['inicio', 'contacto', 'buscar', 'menu']):
            return nombre
    return None

def extract_telefono(texto):
    """Extrae teléfono del texto"""
    # Buscar números de teléfono españoles
    pattern = r'(\+?34\s?[0-9]{9}|[0-9]{9}|[0-9]{3}\s[0-9]{3}\s[0-9]{3})'
    match = re.search(pattern, texto)
    if match:
        telefono = re.sub(r'\s+', '', match.group(1))
        if len(telefono) >= 9:
            return telefono
    return None

def extract_direccion(texto):
    """Extrae dirección del texto"""
    # Buscar texto que parezca una dirección
    pattern = r'(?:Dirección|Dir|D)[:\s]*([^0-9\n\r]{10,100})'
    match = re.search(pattern, texto, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Buscar calles, números, etc.
    pattern = r'([A-ZÁÉÍÓÚÑ][a-záéíóúñ\s]+(?:[0-9]+|[0-9]+\s*[A-Z]?|[0-9]+\s*[a-záéíóúñ]+))'
    match = re.search(pattern, texto)
    if match:
        direccion = match.group(1).strip()
        if len(direccion) > 10 and len(direccion) < 150:
            return direccion
    
    return ''

def extract_email(texto):
    """Extrae email del texto"""
    pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    match = re.search(pattern, texto)
    return match.group(1) if match else ''

def extract_codigo_postal(texto):
    """Extrae código postal del texto"""
    pattern = r'([0-9]{5})'
    match = re.search(pattern, texto)
    return match.group(1) if match else ''

def get_pagination_pages(html_content, base_url, headers, provincia, categoria):
    """Obtiene páginas adicionales de paginación"""
    soup = BeautifulSoup(html_content, 'html.parser')
    paginas = []
    
    # Buscar enlaces de paginación
    pagination_links = soup.find_all('a', href=re.compile(r'page|paged|pagina', re.I))
    
    for link in pagination_links:
        href = link.get('href')
        if href:
            if href.startswith('/'):
                href = 'https://www.cafbl.cat' + href
            elif not href.startswith('http'):
                href = base_url + href
            
            paginas.append(href)
    
    # Limitar a 10 páginas adicionales para evitar demasiadas peticiones
    return paginas[:10]

def scrape_provincia_completa(provincia, categoria, headers):
    """Scrapea una provincia completa con todas las letras"""
    print(f"\n🔍 Scrapeando {provincia} - {categoria}...")
    
    colegiados_provincia = []
    letras = [''] + [chr(i) for i in range(ord('a'), ord('z')+1)] + ['ñ']
    
    for letra in letras:
        print(f"  📝 Buscando letra: '{letra if letra else 'todas'}'")
        
        # Página principal de búsqueda
        html_content = search_colegiados_provincia(provincia, categoria, letra, headers)
        if html_content:
            colegiados_pagina = extract_colegiados_from_page(html_content, provincia, categoria)
            colegiados_provincia.extend(colegiados_pagina)
            print(f"    ✅ Encontrados: {len(colegiados_pagina)} colegiados")
            
            # Buscar páginas adicionales
            paginas = get_pagination_pages(html_content, "https://www.cafbl.cat/es/ciudadania/ciudadania-directorio-de-colegiados/", headers, provincia, categoria)
            
            for i, pagina_url in enumerate(paginas):
                print(f"    📄 Página adicional {i+1}: {pagina_url}")
                html_pagina = get_page_content(pagina_url, headers)
                if html_pagina:
                    colegiados_pagina = extract_colegiados_from_page(html_pagina, provincia, categoria)
                    colegiados_provincia.extend(colegiados_pagina)
                    print(f"      ✅ Encontrados: {len(colegiados_pagina)} colegiados")
                
                time.sleep(1)  # Pausa entre páginas
        
        time.sleep(2)  # Pausa entre letras
    
    # Eliminar duplicados
    colegiados_unicos = remove_duplicates(colegiados_provincia)
    print(f"  🎯 Total {provincia} - {categoria}: {len(colegiados_unicos)} colegiados únicos")
    
    return colegiados_unicos

def remove_duplicates(colegiados):
    """Elimina duplicados basándose en nombre y teléfono"""
    seen = set()
    unicos = []
    
    for colegiado in colegiados:
        # Crear clave única basada en nombre y teléfono
        clave = (colegiado['nombre'].lower().strip(), colegiado['telefono'].strip())
        
        if clave not in seen:
            seen.add(clave)
            unicos.append(colegiado)
    
    return unicos

def save_colegiados_to_csv(colegiados, filename):
    """Guarda colegiados en un archivo CSV"""
    if not colegiados:
        print("⚠️ No hay datos para guardar")
        return
    
    df = pd.DataFrame(colegiados)
    df.to_csv(filename, index=False, encoding='utf-8')
    print(f"💾 Datos guardados en {filename}: {len(colegiados)} colegiados")

def main():
    """Función principal"""
    print("🚀 Iniciando scraper optimizado para CAFBL")
    print("=" * 50)
    
    # Solo las 4 provincias principales que sabemos que funcionan
    provincias = ['Barcelona', 'Lleida', 'Girona', 'Tarragona']
    categorias = ['ejerciente', 'agente_inmobiliario']
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    # Archivo para guardar progresivamente
    filename = f"colegiados_cafbl_optimizado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    total_colegiados = []
    
    for provincia in provincias:
        for categoria in categorias:
            try:
                colegiados_provincia = scrape_provincia_completa(provincia, categoria, headers)
                total_colegiados.extend(colegiados_provincia)
                
                # Guardar después de cada provincia para no perder datos
                save_colegiados_to_csv(total_colegiados, filename)
                
                print(f"✅ {provincia} - {categoria} completado. Total acumulado: {len(total_colegiados)}")
                
            except Exception as e:
                print(f"❌ Error en {provincia} - {categoria}: {e}")
                print("🔄 Continuando con la siguiente...")
                continue
            
            time.sleep(3)  # Pausa entre provincias
    
    # Guardar resultado final
    if total_colegiados:
        final_filename = f"colegiados_cafbl_final_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        save_colegiados_to_csv(total_colegiados, final_filename)
        
        print("\n" + "=" * 50)
        print(f"🎉 SCRAPING COMPLETADO")
        print(f"📊 Total de colegiados encontrados: {len(total_colegiados)}")
        print(f"💾 Archivo final: {final_filename}")
        
        # Mostrar estadísticas por provincia
        df = pd.DataFrame(total_colegiados)
        if not df.empty:
            print("\n📈 Estadísticas por provincia:")
            stats = df.groupby('provincia').size()
            for provincia, count in stats.items():
                print(f"  {provincia}: {count} colegiados")
    else:
        print("❌ No se encontraron colegiados")

if __name__ == "__main__":
    main()
