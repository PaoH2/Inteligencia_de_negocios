const express = require('express');
const cors = require('cors');
// CAMBIO CRÍTICO: Usamos el cliente pg para PostgreSQL
const { Pool } = require('pg'); 

const app = express();
app.use(cors());

// --- CONFIGURACIÓN DE TU BASE DE DATOS POSTGRES ---
// Credenciales públicas proporcionadas por Render
const dbConfig = {
    user: 'dssuser', 
    password: 'yuPOhZsYGqzgYhivaHp694nPZjZE052c', 
    host: 'dpg-d4ke8a2li9vc73dn3a20-a', 
    database: 'gestion_proyectos_y5jj', 
    port: 5432
};

// Crear pool de conexión para PostgreSQL
const pool = new Pool(dbConfig);

// --- RUTA API ---
app.get('/api/datos', async (req, res) => {
    let client;
    try {
        // Conexión desde el pool
        client = await pool.connect(); 
        
        // --- CONSULTA SQL ADAPTADA A POSTGRES ---
        // PostgreSql es case-sensitive y utiliza comillas dobles para nombres que no son minúsculas
        const query = `
             SELECT 
                 p."ID_Proyecto" AS id,
                 p."Nombre_Proyecto" AS name,
                 da."Anio" AS year,
                 pm."Metoddologia_Proyecto" AS method,
                 ea."Area" AS area,
                 
                 -- Sumamos los valores (Aseguramos que los nombres de columna coincidan)
                 SUM(f."PV") AS pv,
                 SUM(f."EV") AS ev,
                 SUM(f."Costo_Real") AS ac,
                 
                 -- Usamos 'Variacion_Esfuerzo' como proxy de Rework (o 0 si es null)
                 COALESCE(SUM(f."Variacion_Esfuerzo"), 0) AS rework,
                 
                 -- KLOC no existe en tu BD, ponemos un valor aleatorio o fijo para que la gráfica Rayleigh funcione
                 50 AS kloc

             FROM "Fact_Gestion_Proyecto" f
             JOIN "DimProyecto" p ON f."ID_Proyecto" = p."ID_Proyecto"
             JOIN "DimAnio" da ON f."ID_Anio" = da."ID_Anio"
             JOIN "Proyecto_Metodologia" pm ON f."ID_Proyecto_Metodologia" = pm."ID_Proyecto_Metodologia"
             JOIN "DimEmpleado_Area" ea ON f."ID_Empleado_Area" = ea."ID_Empleado_Area"
             
             GROUP BY 
                 p."ID_Proyecto", 
                 p."Nombre_Proyecto", 
                 da."Anio", 
                 pm."Metoddologia_Proyecto", 
                 ea."Area"
         `;

        const result = await client.query(query);
        
        // Verificar si trajimos datos
        if (result.rows.length === 0) {
            console.warn("⚠️ La consulta no devolvió datos. Revisa si la tabla 'Fact_Gestion_Proyecto' tiene información.");
        }

        res.json(result.rows);
        
    } catch (err) {
        console.error("❌ Error de Conexión PostgreSQL:", err.message);
        res.status(500).send("Error al conectar con la BD: " + err.message);
    } finally {
        if (client) client.release(); // Liberar el cliente del pool
    }
});

const PORT = 3000;
app.listen(PORT, () => {
    console.log(`Servidor conectado a 'Gestion_Proyectos' en http://localhost:${PORT}`);
});