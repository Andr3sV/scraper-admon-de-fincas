#!/usr/bin/env python3
"""
Script para consolidar todos los CSV de colegiados, quitar duplicados
y agregar columna de tipo de teléfono
"""

import pandas as pd
import glob
import os
from datetime import datetime

def determine_phone_type(phone):
    """Determina si un teléfono es fijo o móvil"""
    if pd.isna(phone) or phone == '':
        return 'desconocido'
    
    # Limpiar el teléfono de espacios y caracteres especiales
    clean_phone = str(phone).replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    
    # Si empieza con +34, quitarlo para el análisis
    if clean_phone.startswith('+34'):
        clean_phone = clean_phone[3:]
    
    # Si empieza con 34, quitarlo para el análisis
    if clean_phone.startswith('34'):
        clean_phone = clean_phone[2:]
    
    # Verificar que sea un número válido
    if not clean_phone.isdigit() or len(clean_phone) < 9:
        return 'desconocido'
    
    # Teléfonos fijos españoles empiezan con 9
    if clean_phone.startswith('9'):
        return 'fijo'
    else:
        return 'móvil'

def consolidate_csv_files():
    """Consolida todos los archivos CSV y elimina duplicados"""
    
    print("🔍 Buscando archivos CSV de colegiados...")
    
    # Buscar todos los archivos CSV que contengan 'colegiados' en el nombre
    csv_files = glob.glob("*colegiados*.csv")
    
    if not csv_files:
        print("❌ No se encontraron archivos CSV de colegiados")
        return
    
    print(f"📁 Encontrados {len(csv_files)} archivos CSV:")
    for file in csv_files:
        print(f"  - {file}")
    
    # Leer y consolidar todos los CSV
    all_data = []
    
    for file in csv_files:
        try:
            print(f"\n📖 Leyendo {file}...")
            df = pd.read_csv(file)
            print(f"  ✅ {len(df)} registros leídos")
            
            # Agregar columna de origen del archivo
            df['archivo_origen'] = file
            
            all_data.append(df)
            
        except Exception as e:
            print(f"  ❌ Error leyendo {file}: {e}")
            continue
    
    if not all_data:
        print("❌ No se pudieron leer archivos CSV")
        return
    
    # Consolidar todos los datos
    print(f"\n🔗 Consolidando {len(all_data)} archivos...")
    consolidated_df = pd.concat(all_data, ignore_index=True)
    print(f"📊 Total de registros consolidados: {len(consolidated_df)}")
    
    # Mostrar columnas disponibles
    print(f"\n📋 Columnas disponibles:")
    for col in consolidated_df.columns:
        print(f"  - {col}")
    
    # Verificar que tenemos las columnas necesarias
    required_columns = ['nombre', 'telefono']
    missing_columns = [col for col in required_columns if col not in consolidated_df.columns]
    
    if missing_columns:
        print(f"❌ Faltan columnas requeridas: {missing_columns}")
        return
    
    # Limpiar datos
    print(f"\n🧹 Limpiando datos...")
    
    # Eliminar filas sin nombre o teléfono
    initial_count = len(consolidated_df)
    consolidated_df = consolidated_df.dropna(subset=['nombre', 'telefono'])
    consolidated_df = consolidated_df[consolidated_df['nombre'].str.strip() != '']
    consolidated_df = consolidated_df[consolidated_df['telefono'].str.strip() != '']
    
    print(f"  ✅ Registros válidos: {len(consolidated_df)} (eliminados {initial_count - len(consolidated_df)})")
    
    # Agregar columna de tipo de teléfono
    print(f"\n📱 Agregando columna de tipo de teléfono...")
    consolidated_df['tipo_telefono'] = consolidated_df['telefono'].apply(determine_phone_type)
    
    # Mostrar distribución de tipos de teléfono
    phone_types = consolidated_df['tipo_telefono'].value_counts()
    print(f"  📊 Distribución de tipos de teléfono:")
    for phone_type, count in phone_types.items():
        print(f"    {phone_type}: {count}")
    
    # Eliminar duplicados basándose en nombre y teléfono
    print(f"\n🔄 Eliminando duplicados...")
    initial_count = len(consolidated_df)
    
    # Crear clave única basada en nombre y teléfono
    consolidated_df['clave_unica'] = consolidated_df['nombre'].str.lower().str.strip() + '|' + consolidated_df['telefono'].str.strip()
    
    # Eliminar duplicados
    consolidated_df = consolidated_df.drop_duplicates(subset=['clave_unica'])
    
    # Eliminar columna temporal
    consolidated_df = consolidated_df.drop('clave_unica', axis=1)
    
    print(f"  ✅ Registros únicos: {len(consolidated_df)} (eliminados {initial_count - len(consolidated_df)} duplicados)")
    
    # Ordenar por nombre
    consolidated_df = consolidated_df.sort_values('nombre')
    
    # Guardar archivo consolidado
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_filename = f"colegiados_cafbl_consolidado_{timestamp}.csv"
    
    print(f"\n💾 Guardando archivo consolidado: {output_filename}")
    consolidated_df.to_csv(output_filename, index=False, encoding='utf-8')
    
    # Mostrar estadísticas finales
    print(f"\n🎯 ESTADÍSTICAS FINALES:")
    print(f"📊 Total de colegiados únicos: {len(consolidated_df)}")
    
    # Estadísticas por tipo de teléfono
    print(f"\n📱 ESTADÍSTICAS POR TIPO DE TELÉFONO:")
    phone_stats = consolidated_df['tipo_telefono'].value_counts()
    for phone_type, count in phone_stats.items():
        percentage = (count / len(consolidated_df)) * 100
        print(f"  {phone_type.capitalize()}: {count} ({percentage:.1f}%)")
    
    # Estadísticas por archivo de origen
    print(f"\n📁 ESTADÍSTICAS POR ARCHIVO DE ORIGEN:")
    origin_stats = consolidated_df['archivo_origen'].value_counts()
    for origin, count in origin_stats.items():
        print(f"  {os.path.basename(origin)}: {count} colegiados")
    
    # Mostrar algunos ejemplos
    print(f"\n📋 PRIMEROS 10 COLEGIADOS:")
    display_df = consolidated_df[['nombre', 'telefono', 'tipo_telefono', 'direccion', 'email']].head(10)
    print(display_df.to_string(index=False))
    
    print(f"\n✅ Consolidación completada exitosamente!")
    print(f"💾 Archivo guardado: {output_filename}")
    
    return consolidated_df

if __name__ == "__main__":
    consolidate_csv_files()
