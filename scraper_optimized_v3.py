#!/usr/bin/env python3
"""
Scraper optimizado para CAFBL - Versión 3
Maneja mejor las letras populares con timeouts más largos y reintentos
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import json
from datetime import datetime
import random

def search_colegiados_optimized_v3():
    """Simula búsquedas optimizadas con manejo mejorado de letras populares"""
    
    base_url = "https://www.cafbl.cat"
    search_url = f"{base_url}/es/"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    # Archivo para guardar progresivamente
    filename = f"colegiados_cafbl_optimizado_v3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    total_colegiados = []
    
    # Búsquedas más exhaustivas
    search_queries = [''] + [chr(i) for i in range(ord('a'), ord('z')+1)] + ['ñ']
    
    print(f"🚀 Iniciando búsquedas optimizadas V3...")
    print(f"📝 Archivo de guardado: {filename}")
    print("💡 Manejo mejorado de letras populares con timeouts más largos")
    print("=" * 70)
    
    for i, query in enumerate(search_queries):
        print(f"\n🔍 Búsqueda {i+1}/{len(search_queries)}: '{query if query else 'todas'}'")
        
        # Determinar si es una letra popular (que suele tener muchos colegiados)
        is_popular_letter = query in ['', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'i', 'j', 'l', 'm', 'n', 'o', 'p', 'r', 's', 't', 'u', 'ñ']
        
        if is_popular_letter:
            print(f"  ⚠️  Letra popular detectada - usando timeout MUY extendido y reintentos")
            timeout = 180  # 180 segundos (3 minutos) para letras populares
            max_retries = 3
            delay_between_retries = 15
        else:
            print(f"  ✅ Letra menos común - timeout estándar")
            timeout = 30  # 30 segundos para letras menos comunes
            max_retries = 2
            delay_between_retries = 5
        
        success = False
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"  🔄 Reintento {attempt + 1}/{max_retries} para '{query}'")
                    time.sleep(delay_between_retries)
                
                # Parámetros de búsqueda
                params = {'s': query, 'e_search_props': ''}
                
                print(f"  📡 Enviando request (timeout: {timeout}s)...")
                response = requests.get(search_url, headers=headers, params=params, timeout=timeout)
                response.raise_for_status()
                
                print(f"  ✅ Respuesta recibida: {len(response.text)} caracteres")
                
                # Extraer colegiados de esta página
                page_colegiados = extract_colegiados_from_search_page(response.text)
                if page_colegiados:
                    total_colegiados.extend(page_colegiados)
                    print(f"  📊 Encontrados {len(page_colegiados)} colegiados en esta búsqueda")
                    print(f"  📈 Total acumulado: {len(total_colegiados)} colegiados")
                
                # Buscar enlaces de paginación para obtener más resultados
                pagination_colegiados = get_colegiados_from_pagination_v3(response.text, base_url, headers, is_popular_letter)
                if pagination_colegiados:
                    total_colegiados.extend(pagination_colegiados)
                    print(f"  📄 Encontrados {len(pagination_colegiados)} colegiados adicionales en paginación")
                    print(f"  📈 Total acumulado: {len(total_colegiados)} colegiados")
                
                # Eliminar duplicados y guardar progresivamente
                total_colegiados = remove_duplicates(total_colegiados)
                save_colegiados_to_csv(total_colegiados, filename)
                
                print(f"  💾 Datos guardados progresivamente: {len(total_colegiados)} colegiados únicos")
                
                success = True
                break  # Salir del bucle de reintentos
                
            except requests.exceptions.Timeout:
                print(f"  ⏰ Timeout en intento {attempt + 1} para '{query}' (timeout: {timeout}s)")
                if attempt < max_retries - 1:
                    print(f"  ⏳ Esperando {delay_between_retries}s antes del reintento...")
                else:
                    print(f"  ❌ Agotados todos los reintentos para '{query}'")
            except requests.RequestException as e:
                print(f"  ❌ Error en la búsqueda '{query}' (intento {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    print(f"  ⏳ Esperando {delay_between_retries}s antes del reintento...")
                else:
                    print(f"  🔄 Continuando con la siguiente búsqueda...")
                    break
            except Exception as e:
                print(f"  ❌ Error inesperado en '{query}' (intento {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    print(f"  ⏳ Esperando {delay_between_retries}s antes del reintento...")
                else:
                    print(f"  🔄 Continuando con la siguiente búsqueda...")
                    break
        
        if not success:
            print(f"  ❌ No se pudo completar la búsqueda '{query}' después de {max_retries} intentos")
        
        # Pausa entre requests - más larga para letras populares
        if is_popular_letter:
            delay = random.uniform(15, 25)  # 15-25 segundos para letras populares
            print(f"  ⏳ Pausa MUY extendida: {delay:.1f}s (letra popular)")
        else:
            delay = random.uniform(3, 6)   # 3-6 segundos para letras menos comunes
            print(f"  ⏳ Pausa estándar: {delay:.1f}s")
        
        time.sleep(delay)
    
    print(f"\n" + "=" * 70)
    print(f"🎉 BÚSQUEDAS COMPLETADAS")
    print(f"📊 Total final de colegiados únicos: {len(total_colegiados)}")
    
    return total_colegiados

def extract_colegiados_from_search_page(html_content):
    """Extrae colegiados de una página de resultados de búsqueda"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar elementos que contengan información de colegiados
    # Basándome en la imagen, busco elementos con nombres, teléfonos y direcciones
    
    # Buscar por estructura de resultados
    result_elements = soup.find_all(['div', 'article', 'section'], 
                                  class_=re.compile(r'result|item|colegiado|profesional|directorio|card', re.I))
    
    if not result_elements:
        # Buscar por elementos que contengan información de contacto
        result_elements = soup.find_all(['div', 'article'], 
                                      string=re.compile(r'[A-ZÀ-ÿ][a-zÀ-ÿ]+\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+'))
    
    print(f"    🔍 Encontrados {len(result_elements)} posibles elementos de resultados")
    
    for element in result_elements:
        colegiado = extract_colegiado_info_optimized(element)
        if colegiado:
            colegiados.append(colegiado)
    
    # Si no encontramos nada por estructura, buscar por patrones de texto
    if not colegiados:
        colegiados = extract_colegiados_by_patterns_optimized(html_content)
        print(f"    🔍 Usando patrones de texto: {len(colegiados)} colegiados encontrados")
    
    return colegiados

def extract_colegiados_by_patterns_optimized(html_content):
    """Extrae colegiados usando patrones de texto mejorados"""
    colegiados = []
    
    # Patrones más flexibles para encontrar información
    patterns = [
        # Patrón 1: Nombre, teléfono, dirección
        r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)[^0-9]*?(\+?[0-9\s\-\(\)]{9,})[^A-Z]*?([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona|Cataluña)[^0-9]*)',
        
        # Patrón 2: Nombre seguido de teléfono
        r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)[^0-9]*?(\+?[0-9\s\-\(\)]{9,})',
        
        # Patrón 3: Teléfono seguido de dirección
        r'(\+?[0-9\s\-\(\)]{9,})[^A-Z]*?([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona|Cataluña)[^0-9]*)',
        
        # Patrón 4: Buscar nombres de personas (mayúscula inicial, seguida de minúsculas)
        r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+){1,4})'
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, html_content, re.DOTALL | re.IGNORECASE)
        
        for match in matches:
            if len(match) >= 2:
                if len(match) == 2:
                    if pattern == patterns[1]:  # Nombre + teléfono
                        nombre, telefono = match[0].strip(), match[1].strip()
                        direccion = ''
                    elif pattern == patterns[2]:  # Teléfono + dirección
                        telefono, direccion = match[0].strip(), match[1].strip()
                        nombre = ''
                    else:  # Solo nombre
                        nombre, telefono, direccion = match[0].strip(), '', ''
                else:
                    nombre, telefono, direccion = match[0].strip(), match[1].strip(), match[2].strip()
                
                # Validar que tenemos al menos nombre y teléfono
                if nombre and telefono and len(nombre) > 3 and len(telefono) >= 9:
                    colegiados.append({
                        'nombre': nombre,
                        'telefono': telefono,
                        'direccion': direccion,
                        'email': '',
                        'provincia': extract_provincia_from_text(direccion),
                        'categoria': 'ejerciente'
                    })
    
    return colegiados

def extract_provincia_from_text(texto):
    """Extrae la provincia del texto de dirección"""
    provincias = ['Barcelona', 'Lleida', 'Girona', 'Tarragona']
    for provincia in provincias:
        if provincia.lower() in texto.lower():
            return provincia
    return ''

def extract_colegiado_info_optimized(element):
    """Extrae información de un elemento de colegiado con validación mejorada"""
    text = element.get_text(strip=True)
    
    # Patrones para extraer información
    nombre_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zÀ-ÿ]+)*)'
    telefono_pattern = r'(\+?[0-9\s\-\(\)]{9,})'
    direccion_pattern = r'([A-ZÀ-ÿ][a-zÀ-ÿ\s,]+(?:Barcelona|Lleida|Girona|Tarragona|Cataluña)[^0-9]*)'
    email_pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    
    nombre = re.search(nombre_pattern, text)
    telefono = re.search(telefono_pattern, text)
    direccion = re.search(direccion_pattern, text)
    email = re.search(email_pattern, text)
    
    # Validar que tenemos al menos nombre y teléfono
    if nombre and telefono and len(nombre.group(1).strip()) > 3 and len(telefono.group(1).strip()) >= 9:
        return {
            'nombre': nombre.group(1).strip(),
            'telefono': telefono.group(1).strip(),
            'direccion': direccion.group(1).strip() if direccion else '',
            'email': email.group(1).strip() if email else '',
            'provincia': extract_provincia_from_text(direccion.group(1).strip() if direccion else ''),
            'categoria': 'ejerciente'
        }
    
    return None

def get_colegiados_from_pagination_v3(html_content, base_url, headers, is_popular_letter):
    """Obtiene colegiados de páginas adicionales con manejo mejorado para letras populares"""
    soup = BeautifulSoup(html_content, 'html.parser')
    colegiados = []
    
    # Buscar enlaces de paginación
    pagination_links = soup.find_all('a', href=re.compile(r'page|paged|pagina', re.I))
    
    if not pagination_links:
        # Buscar números de página
        pagination_links = soup.find_all('a', string=re.compile(r'^\d+$'))
    
    print(f"    📄 Encontrados {len(pagination_links)} enlaces de paginación")
    
    # Para letras populares, procesar menos páginas pero con más cuidado
    if is_popular_letter:
        max_pages = 10  # Menos páginas para letras populares
        page_delay = 2   # Pausa más larga entre páginas
        print(f"    ⚠️  Letra popular: procesando máximo {max_pages} páginas con pausas de {page_delay}s")
    else:
        max_pages = 15  # Más páginas para letras menos comunes
        page_delay = 1   # Pausa estándar entre páginas
        print(f"    ✅ Letra menos común: procesando máximo {max_pages} páginas con pausas de {page_delay}s")
    
    # Obtener colegiados de las páginas adicionales
    for i, link in enumerate(pagination_links[:max_pages]):
        href = link.get('href')
        if href:
            page_url = href if href.startswith('http') else base_url + href
            
            try:
                print(f"      📄 Página {i+1}: {page_url}")
                
                # Timeout más largo para páginas de letras populares
                page_timeout = 120 if is_popular_letter else 30
                response = requests.get(page_url, headers=headers, timeout=page_timeout)
                response.raise_for_status()
                
                page_colegiados = extract_colegiados_from_search_page(response.text)
                if page_colegiados:
                    colegiados.extend(page_colegiados)
                    print(f"        ✅ Encontrados {len(page_colegiados)} colegiados en esta página")
                
                time.sleep(page_delay)  # Pausa entre páginas
                
            except requests.exceptions.Timeout:
                print(f"        ⏰ Timeout en página {page_url} (timeout: {page_timeout}s)")
                if is_popular_letter:
                    print(f"        ⏳ Pausa extendida por letra popular...")
                    time.sleep(page_delay * 2)
                continue
            except requests.RequestException as e:
                print(f"        ❌ Error obteniendo página {page_url}: {e}")
                continue
            except Exception as e:
                print(f"        ❌ Error inesperado en página {page_url}: {e}")
                continue
    
    return colegiados

def remove_duplicates(colegiados):
    """Elimina duplicados basándose en nombre y teléfono"""
    unique_colegiados = []
    seen_keys = set()
    
    for colegiado in colegiados:
        # Crear clave única basada en nombre y teléfono
        nombre = colegiado.get('nombre', '').lower().strip()
        telefono = colegiado.get('telefono', '').strip()
        
        if nombre and telefono:
            key = (nombre, telefono)
            if key not in seen_keys:
                seen_keys.add(key)
                unique_colegiados.append(colegiado)
    
    return unique_colegiados

def save_colegiados_to_csv(colegiados, filename):
    """Guarda colegiados en un archivo CSV"""
    if not colegiados:
        return
    
    df = pd.DataFrame(colegiados)
    df.to_csv(filename, index=False, encoding='utf-8')

def main():
    """Función principal"""
    print("🚀 Iniciando scraping optimizado V3 del directorio de colegiados via búsquedas...")
    print("💡 Este scraper maneja mejor las letras populares con timeouts extendidos y reintentos")
    
    # Buscar colegiados
    colegiados = search_colegiados_optimized_v3()
    
    if colegiados:
        print(f"\n🎯 RESULTADO FINAL:")
        print(f"📊 Total de colegiados únicos encontrados: {len(colegiados)}")
        
        # Crear DataFrame y guardar CSV final
        df = pd.DataFrame(colegiados)
        final_filename = f"colegiados_cafbl_final_v3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        df.to_csv(final_filename, index=False, encoding='utf-8')
        print(f"💾 Archivo final guardado en: {final_filename}")
        
        # Mostrar algunos ejemplos
        print("\n📋 Primeros 10 colegiados:")
        print(df.head(10).to_string(index=False))
        
        # Estadísticas
        print(f"\n📈 ESTADÍSTICAS:")
        print(f"- Con teléfono: {len(df[df['telefono'] != ''])}")
        print(f"- Con dirección: {len(df[df['direccion'] != ''])}")
        print(f"- Con email: {len(df[df['email'] != ''])}")
        print(f"- Con provincia: {len(df[df['provincia'] != ''])}")
        
        # Estadísticas por provincia
        if 'provincia' in df.columns:
            print(f"\n🗺️  ESTADÍSTICAS POR PROVINCIA:")
            stats = df.groupby('provincia').size()
            for provincia, count in stats.items():
                if provincia:
                    print(f"  {provincia}: {count} colegiados")
        
    else:
        print("❌ No se pudieron extraer datos de colegiados")

if __name__ == "__main__":
    main()
