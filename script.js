// ==========================================
// 1. CONFIGURACIÓN DE ACCESO (LOGIN)
// ==========================================
function validarLogin() {
    const userIn = document.getElementById('username').value;
    const passIn = document.getElementById('password').value;
    const userCorrecto = "admin";
    const passCorrecto = "1234";

    const loginDiv = document.getElementById('login-container');
    const mainDiv = document.getElementById('main-content');
    const errorMsg = document.getElementById('error-login');

    if (userIn === userCorrecto && passIn === passCorrecto) {
        loginDiv.style.setProperty("display", "none", "important");
        mainDiv.style.setProperty("display", "block", "important");
        // Load initial data from backend
        actualizarInterfaz();
    } else {
        errorMsg.style.display = 'block';
        alert("Usuario o contraseña incorrectos");
    }
}

function cerrarSesion() {
    if (confirm("¿Estás seguro de que deseas salir del sistema?")) {
        document.getElementById('main-content').style.display = 'none';
        document.getElementById('login-container').style.display = 'flex';
        document.getElementById('username').value = "";
        document.getElementById('password').value = "";
    }
}

// ==========================================
// 2. ESTADO DEL SISTEMA (Inventario y Finanzas)
// ==========================================
 

// ==========================================
// 4. LÓGICA DE NEGOCIO (Ventas y Producción)
// ==========================================
async function preparar(tipo) {
    try {
        const response = await fetch(`/api/preparar/${tipo}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Actualizar interfaz con los nuevos valores del backend
            await actualizarInterfaz();
            
            console.log(`Producción exitosa: ${tipo}`);
        } else {
            alert(`⚠️ Error: ${data.error}`);
        }
    } catch (error) {
        console.error("Error al preparar bebida:", error);
        alert("Error de conexión con el servidor.");
    }
}

// ==========================================
// 5. GESTIÓN DE SUMINISTROS (Entradas)
// ==========================================
async function cargarInventario() {
    const c = parseInt(document.getElementById('input-cafe').value) || 0;
    const a = parseInt(document.getElementById('input-agua').value) || 0;
    const l = parseInt(document.getElementById('input-leche').value) || 0;
    const z = parseInt(document.getElementById('input-azucar').value) || 0;

    if (c === 0 && a === 0 && l === 0 && z === 0) return;

    try {
        const payload = {
            cafe: c,
            agua: a,
            leche: l,
            azucar: z
        };

        const response = await fetch('/api/cargar-inventario/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Limpieza de Inputs
            document.getElementById('input-cafe').value = "";
            document.getElementById('input-agua').value = "";
            document.getElementById('input-leche').value = "";
            document.getElementById('input-azucar').value = "";

            await actualizarInterfaz();
            alert("📦 Inventario actualizado correctamente.");
        } else {
            alert(`⚠️ Error: ${data.error}`);
        }
    } catch (error) {
        console.error("Error al cargar inventario:", error);
        alert("Error de conexión con el servidor.");
    }
}

// ==========================================
// 6. MOTOR DE REGISTRO Y EXPORTACIÓN
// ==========================================

async function actualizarInterfaz() {
    try {
        const response = await fetch(`/api/estadisticas/?t=${new Date().getTime()}`);
        const data = await response.json();
        
        document.getElementById('inv-cafe').innerText = data.inventario.cafe || 0;
        document.getElementById('inv-agua').innerText = data.inventario.agua || 0;
        document.getElementById('inv-leche').innerText = data.inventario.leche || 0;
        document.getElementById('inv-azucar').innerText = data.inventario.azucar || 0;
        
        document.getElementById('total-ventas').innerText = data.ventas_totales;
        document.getElementById('utilidad-total').innerText = `$${parseFloat(data.utilidad_total).toFixed(2)}`;
    } catch (error) {
        console.error("Error al obtener estadísticas:", error);
    }
}

async function exportarExcel() {
    try {
        const response = await fetch('/api/historial/');
        const data = await response.json();
        
        const historial_completo = data.historial;

        if (!historial_completo || historial_completo.length === 0) {
            alert("No hay datos para exportar.");
            return;
        }

        const hoja = XLSX.utils.json_to_sheet(historial_completo);

        const anchos = [
            { wch: 20 }, { wch: 22 }, { wch: 10 }, { wch: 10 }, 
            { wch: 10 }, { wch: 10 }, { wch: 12 }, { wch: 15 }, 
            { wch: 12 }
        ];
        hoja['!cols'] = anchos;

        const libro = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(libro, hoja, "Reporte_Produccion");

        const fechaStr = new Date().toISOString().slice(0, 10);
        XLSX.writeFile(libro, `Coffee_Audit_${fechaStr}.xlsx`);
    } catch (error) {
        console.error("Error al exportar excel:", error);
        alert("Ocurrió un error al obtener los datos para el reporte.");
    }
}