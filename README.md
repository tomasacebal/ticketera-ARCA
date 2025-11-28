# Ticketera ARCA (Windows)

Este proyecto contiene un script en Python para la impresión de tickets fiscales y comandas utilizando comandos ESC/POS. Está diseñado para funcionar en Windows y es compatible con la API de facturación "Mr Bot" de Agustín Bustos Piasentini.

Incluye generación de código QR según la normativa de ARCA (AFIP).

## Requisitos

- Windows
- Python 3.x
- Impresora térmica compatible con ESC/POS instalada en Windows.

## Instalación

1.  Clonar el repositorio.
2.  Instalar las dependencias:

    ```bash
    pip install -r requirements.txt
    ```

## Configuración

1.  Copiar el archivo `.env.example` a `.env`:

    ```bash
    cp .env.example .env
    ```

2.  Editar `.env` con los datos de tu comercio y el nombre de la impresora configurada en Windows.

    ```ini
    DENOMINACION=MI NEGOCIO S.A.
    CUIT_REPRESENTANTE=30123456789
    DOMICILIO=AV. SIEMPRE VIVA 742
    INGRESOS_BRUTOS=30123456789
    PRINTER_NAME=Nombre_De_Tu_Impresora_En_Windows
    ```

## Uso

El módulo principal es `printing_service.py`.

Puede ser importado en otros scripts para generar los comandos de impresión o enviar datos directamente a la impresora.

Ejemplo de uso básico (programático):

```python
from printing_service import generate_fiscal_ticket_commands, send_raw_to_printer
from config import PRINTER_NAME

# ... obtener invoice_data y afip_response de tu sistema de facturación ...

raw_commands = generate_fiscal_ticket_commands(invoice_data, afip_response)
send_raw_to_printer(PRINTER_NAME, raw_commands)
```

## Créditos

- Adaptado para uso con API de Facturación Mr Bot.
