import pandas as pd
import re
from datetime import datetime

def format_phone_number(phone):
    """
    Formatea el número de teléfono para que no tenga espacios y siempre empiece por +34
    """
    if pd.isna(phone) or phone == '':
        return ''
    
    # Convertir a string y limpiar
    phone_str = str(phone).strip()
    
    # Si ya empieza con +34, solo limpiar espacios
    if phone_str.startswith('+34'):
        return phone_str.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    
    # Si empieza con 34, agregar +
    if phone_str.startswith('34'):
        clean_phone = phone_str.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        return f"+{clean_phone}"
    
    # Si no empieza con 34, agregar +34
    clean_phone = phone_str.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    
    # Si el número tiene 9 dígitos (formato español), agregar +34
    if len(clean_phone) == 9 and clean_phone.isdigit():
        return f"+34{clean_phone}"
    
    # Si tiene más de 9 dígitos, asumir que ya incluye código de país
    if len(clean_phone) > 9:
        return f"+{clean_phone}"
    
    # Para otros casos, agregar +34
    return f"+34{clean_phone}"

def create_formatted_csv():
    """
    Crea un nuevo CSV con los números de teléfono formateados
    """
    # Leer el archivo consolidado
    input_file = 'colegiados_cafbl_consolidado_20250825_153143.csv'
    df = pd.read_csv(input_file)
    
    print(f"Procesando {len(df)} registros...")
    
    # Aplicar el formateo de teléfonos
    df['telefono_formateado'] = df['telefono'].apply(format_phone_number)
    
    # Crear nuevo DataFrame con las columnas deseadas
    result_df = df[['nombre', 'telefono_formateado', 'direccion', 'email', 'provincia', 'categoria', 'tipo_telefono']].copy()
    
    # Renombrar la columna del teléfono
    result_df = result_df.rename(columns={'telefono_formateado': 'telefono'})
    
    # Generar nombre del archivo con timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f'colegiados_cafbl_formateado_{timestamp}.csv'
    
    # Guardar el archivo
    result_df.to_csv(output_file, index=False, encoding='utf-8')
    
    print(f"✅ Archivo creado: {output_file}")
    print(f"📊 Total de registros: {len(result_df)}")
    
    # Mostrar algunos ejemplos de formateo
    print("\n📱 Ejemplos de formateo de teléfonos:")
    sample_data = df[['telefono', 'telefono_formateado']].head(10)
    for idx, row in sample_data.iterrows():
        if not pd.isna(row['telefono']) and row['telefono'] != '':
            print(f"  {row['telefono']} → {row['telefono_formateado']}")
    
    # Estadísticas de tipos de teléfono
    print(f"\n📈 Distribución por tipo de teléfono:")
    tipo_counts = result_df['tipo_telefono'].value_counts()
    for tipo, count in tipo_counts.items():
        print(f"  {tipo}: {count} ({count/len(result_df)*100:.1f}%)")
    
    return output_file

if __name__ == "__main__":
    output_file = create_formatted_csv()
    print(f"\n🎯 Archivo final guardado como: {output_file}")
