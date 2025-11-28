class ProjectModel {
    constructor() {
        this.database = []; // Iniciamos vacío, esperando datos reales
        // DEFINICIÓN DE LA URL DE LA API DE FASTAPI (CAPA ANALÍTICA)
        // Nota: Si el frontend se despliega en Render, esta URL debería ser pública.
        this.API_BASE_URL = 'http://127.0.0.1:8000/api/olap'; 
        this.DSS_TOKEN = 'Bearer DSS-Access-Token'; // Token para el Scorecard
    }

    /**
     * Obtiene los proyectos desde la API del Cubo OLAP (FastAPI)
     */
    async fetchProjects() {
        // La consulta base ahora llama al endpoint del Cubo OLAP
        const endpoint = '/query?group_by_dimension=Proyecto'; // Vista inicial por Proyecto
        const url = `${this.API_BASE_URL}${endpoint}`;
        
        try {
            // Hacemos la petición a la API de FastAPI
            const headers = { 'Authorization': this.DSS_TOKEN };
            const response = await fetch(url, { headers });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(`Error ${response.status}: ${error.detail || 'Fallo en la consulta del Cubo.'}`);
            }
            
            const data = await response.json();
            
            // Asignamos los datos reales del Cubo (que ya vienen calculados)
            this.database = data.map(item => ({
                id: item.proyecto, // Usamos el nombre del proyecto como ID
                name: item.proyecto,
                year: item.anio, // Esto puede ser un problema si el Cubo no está agrupado por año
                
                // Mapeamos los KPIs de EVM
                pv: item.schedule_variance_sum, // SV como proxy de varianza
                ev: item.cpi_index_promedio, // CPI como proxy de eficiencia
                ac: item.spi_index_promedio, // SPI como proxy de cronograma
                rework: item.densidad_defectos_promedio,
                kloc: 50 // KLOC sigue siendo un valor fijo de demostración
            }));
            
            return this.database;

        } catch (error) {
            console.error("Error conectando al Cubo OLAP:", error.message);
            console.warn("Cargando datos de respaldo (DEMO) debido a fallo de conexión...");
            
            // Si falla la conexión, cargamos datos falsos para que no se rompa la app
            View.displayAlert('red', 'Conexión Fallida', error.message);

            return [
                { id: 1, name: "PROYECTO FALLA", year: 2024, method: "Error", area: "Alerta", pv: -1000, ev: 0.8, ac: 1.2, rework: 0.2, kloc: 50 }
            ];
        }
    }

    // --- Funciones Auxiliares para Filtros ---

    getUniqueYears(data) {
        // Obtenemos los años únicos del conjunto de datos
        if(!data || data.length === 0) return [];
        return [...new Set(data.map(d => d.year))].sort((a, b) => b - a);
    }

    getUniqueMethods(data) {
        // Obtener métodos únicos (Simulados, ya que el Cubo no los devuelve directamente)
        return ['Scrum', 'Kanban', 'Waterfall'];
    }

    // El cálculo Rayleigh ahora debería hacerse en la API (POST)
    // Pero si se necesita la lógica en el frontend, aquí está:
    calculateRayleigh(kloc, complexity) {
        const K = kloc * 25 * complexity; 
        const tm = 4 * complexity;
        const labels = Array.from({length: 12}, (_, i) => `Mes ${i+1}`);
        const dataPoints = labels.map((_, t) => {
            const time = t + 1;
            return (K / (tm*tm)) * time * Math.exp(-(time*time)/(2*tm*tm));
        });
        return { 
            labels, 
            dataPoints, 
            total: Math.round(dataPoints.reduce((a,b)=>a+b,0)),
            peakMonth: Math.round(tm)
        };
    }
}