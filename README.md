# Ticketera ARCA (Windows)

Este proyecto contiene un script en Python para la impresion de tickets fiscales usando comandos ESC/POS. Esta diseñado para funcionar en Windows y es compatible con la API de facturacion "Mr Bot" de Agustin Bustos Piasentini (https://facturador-web.mrbot.com.ar/).

Incluye generacion de codigo QR segun la normativa de ARCA (AFIP).

Esta optimizado para impresoras de 80mm.

## Requisitos

- Windows
- Python 3.x
- Impresora termica compatible con ESC/POS instalada en Windows.

## Instalacion

1.  Clonar el repositorio.
2.  Instalar las dependencias:

    ```bash
    pip install -r requirements.txt
    ```

## Configuracion

1.  Copiar el archivo `.env.example` a `.env`:

    ```bash
    cp .env.example .env
    ```

2.  Editar `.env` con los datos de tu comercio y el nombre de la impresora configurada en Windows.

    ```ini
    DENOMINACION=MI NEGOCIO S.A.
    CUIT_REPRESENTANTE=30123456789
    DOMICILIO=AV. JUAN DOMINGO PERON 742
    INGRESOS_BRUTOS=30123456789
    PRINTER_NAME=Nombre_De_Tu_Impresora_En_Windows
    ```

## Uso

El modulo principal es `printing_service.py`.

Puede ser importado en otros scripts para generar los comandos de impresion o enviar datos directamente a la impresora.

Ejemplo de uso basico (programatico):

```python
from printing_service import generate_fiscal_ticket_commands, send_raw_to_printer
from config import PRINTER_NAME

# ... obtener invoice_data y afip_response de tu sistema de facturacion ...

raw_commands = generate_fiscal_ticket_commands(invoice_data, afip_response)
send_raw_to_printer(PRINTER_NAME, raw_commands)
```

## Creditos

- Adaptado para uso con API de Facturacion Mr Bot de Agustin Bustos Piasentini (https://facturador-web.mrbot.com.ar/).
