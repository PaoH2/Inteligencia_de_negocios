import pandas as pd
import random
import datetime
from sqlalchemy import create_engine
from decimal import Decimal
import numpy as np # Necesario para la simulación de datos (aunque no se ve en el extracto, es estándar)

# -------------------------------------------------------------------------
# CONFIGURACIÓN DE CONEXIÓN CRÍTICA (POSTGRESQL EN LA NUBE)
# -------------------------------------------------------------------------
# Credenciales de Render proporcionadas
DB_CONNECTION_STR = 'postgresql+psycopg2://dssuser:yuPOhZsYGqzgYhivaHp694nPZjZE052c@dpg-d4ke8a2li9vc73dn3a20-a:5432/gestion_proyectos_y5jj'
db_connection = create_engine(DB_CONNECTION_STR)

# Cantidad de datos de prueba a generar
NUM_REGISTROS = 1000

print("--- INICIANDO PROCESO ETL ---")

# -------------------------------------------------------------------------
# 1. EXTRACCIÓN (LOOKUPS DE DIMENSIONES)
# -------------------------------------------------------------------------
# Traemos los IDs existentes para asegurar integridad referencial
print("1. Extrayendo IDs de dimensiones...")
# ADVERTENCIA: PostgreSQL es sensible a mayúsculas/minúsculas. Usaremos comillas dobles para los nombres originales.
try:
    ids_proyectos = pd.read_sql('SELECT "ID_Proyecto" FROM "DimProyecto"', db_connection)['ID_Proyecto'].tolist()
    ids_empleados = pd.read_sql('SELECT "ID_Empleado" FROM "DimEmpleado"', db_connection)['ID_Empleado'].tolist()
    ids_tareas = pd.read_sql('SELECT "ID_Tarea" FROM "DimTarea"', db_connection)['ID_Tarea'].tolist()
    df_tarifas = pd.read_sql('SELECT "ID_Empleado_Tarifa_Hora", "Tarifa_Hora" FROM "DimEmpleado_Tarifa_Hora"', db_connection)
except Exception as e:
    print(f"ERROR: Falló la extracción inicial. Asegúrese de que las tablas estén creadas en PostgreSQL. Detalle: {e}")
    exit()


# -------------------------------------------------------------------------
# 2. TRANSFORMACIÓN Y GENERACIÓN (Lógica de Negocio Kimball)
# -------------------------------------------------------------------------
print(f"2. Generando {NUM_REGISTROS} registros con lógica de negocio...")

data_rows = []

start_date = datetime.date(2020, 1, 1)
end_date = datetime.date(2025, 12, 31)
dias_totales = (end_date - start_date).days

# Aseguramos el uso de numpy para simulación si se requiere
if 'numpy' not in globals():
    import numpy as np

for _ in range(NUM_REGISTROS):
    # --- A. Selección Aleatoria de Dimensiones ---
    id_proj = random.choice(ids_proyectos)
    id_emp = random.choice(ids_empleados)
    id_tarea = random.choice(ids_tareas)
    
    # Seleccionar tarifa y obtener su valor monetario
    tarifa_row = df_tarifas.sample(1).iloc[0]
    id_tarifa = tarifa_row['ID_Empleado_Tarifa_Hora']
    valor_tarifa = float(tarifa_row['Tarifa_Hora'])
    
    # Generar fecha aleatoria
    random_days = random.randint(0, dias_totales)
    fecha_actual = start_date + datetime.timedelta(days=random_days)
    
    # Dimensiones de Tiempo
    id_dia = fecha_actual.day
    id_mes = fecha_actual.month
    id_anio = fecha_actual.year - 2019 
    id_trimestre = (fecha_actual.month - 1) // 3 + 1
    
    # --- B. Simulación de Esfuerzo y Costos (Grano: Registro diario) ---
    horas_plan = random.randint(2, 8)
    factor_realidad = random.uniform(0.5, 1.5) 
    horas_reales = round(horas_plan * factor_realidad, 2)
    avance_pct = random.uniform(0.1, 1.0)

    # --- C. Cálculos de KPIs (EVM) ---
    costo_real = round(horas_reales * valor_tarifa, 2)
    pv = round(horas_plan * valor_tarifa, 2)
    ev = round(pv * avance_pct, 2)
    sv = round(ev - pv, 2)
    var_esfuerzo = round(horas_reales - horas_plan, 2)

    # --- D. Construcción de la Fila ---
    # Nota: Los nombres de columna deben coincidir con su tabla Fact_Gestion_Proyecto (PascalCase en SQL)
    row = {
        'ID_Proyecto': id_proj,
        'ID_Empleado': id_emp,
        'ID_Empleado_Tarifa_Hora': id_tarifa,
        'ID_Tarea': id_tarea,
        'ID_Dia': id_dia,
        'ID_Mes': id_mes,
        'ID_Anio': id_anio,
        'ID_Trismestre': id_trimestre,
        'Horas_Reales': horas_reales,
        'Costo_Real': costo_real,
        'Horas_Planificadas': horas_plan,
        'EV': ev,
        'PV': pv,
        'SV': sv,
        'Variacion_Esfuerzo': var_esfuerzo,
        
        # Dummies para completar FKs obligatorias (Valores aleatorios simples)
        'ID_Proyecto_Estado': random.randint(1, 5) if random.randint(1, 5) >= 1 else None, 
        'ID_Proyecto_Tipo': random.randint(1, 4) if random.randint(1, 4) >= 1 else None,
        'ID_Empleado_Rol': random.randint(1, 6) if random.randint(1, 6) >= 1 else None,
        'ID_Empleado_Area': random.randint(1, 5) if random.randint(1, 5) >= 1 else None,
        'ID_Empleado_Perfil': random.randint(1, 4) if random.randint(1, 4) >= 1 else None,
        'ID_Tarea_Tipo': random.randint(1, 6) if random.randint(1, 6) >= 1 else None,
        'ID_Tarea_Estado': random.randint(1, 4) if random.randint(1, 4) >= 1 else None,
        'ID_Tarea_Horas_Planificadas': random.randint(1, 6) if random.randint(1, 6) >= 1 else None,
        'ID_Proyecto_Metodologia': random.randint(1, 6) if random.randint(1, 6) >= 1 else None,
        
        # IDs por defecto (Dummy '1' o un valor bajo)
        'ID_Sprint': 1,
        'ID_Fecha_Inicio_Sprint': 1,
        'ID_Fecha_Fin_Sprint': 1,
        'ID_Historia': 1,
        'ID_Historia_Descripccion': 1,
        'ID_Historia_Persona_Asignada': 1,
        'ID_Fecha_Inicio_Historia': 1,
        'ID_Fecha_Fin_Historia': 1
    }
    data_rows.append(row)

# Crear DataFrame
df_fact = pd.DataFrame(data_rows)

# -------------------------------------------------------------------------
# 3. CARGA (LOAD)
# -------------------------------------------------------------------------
print(f"3. Cargando datos en PostgreSQL ({len(df_fact)} filas)...")

# 'if_exists="append"' agrega los datos sin borrar la tabla
try:
    # Usamos el parámetro chunksize para manejar la carga de 1000 filas
    df_fact.to_sql('fact_gestion_proyecto', con=db_connection, if_exists='append', index=False, chunksize=500)
    print("--- ÉXITO: Carga completada correctamente ---")
except Exception as e:
    print(f"--- ERROR: Falló la carga: {e}")