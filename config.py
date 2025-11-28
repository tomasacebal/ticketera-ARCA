import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env si existe
load_dotenv()

# Datos del Emisor
DENOMINACION = os.getenv("DENOMINACION", "NOMBRE DEL COMERCIO")
CUIT_REPRESENTANTE = os.getenv("CUIT_REPRESENTANTE", "20000000001")
DOMICILIO = os.getenv("DOMICILIO", "Dirección del Comercio")

# Configuración AFIP
AFIP_CONFIG = {
    "ingresos_brutos": os.getenv("INGRESOS_BRUTOS", "00000000")
}

# Configuración de Impresora
PRINTER_NAME = os.getenv("PRINTER_NAME", "NombreImpresora")
