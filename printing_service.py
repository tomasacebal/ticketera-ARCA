"""Servicios de impresion ESC/POS para tickets.

Incluye utilidades para formar comandos crudos compatibles con impresoras
termicas, impresion de codigo QR (ARCA) y helpers para enviar a la impresora.
"""

import win32print
import datetime
import time
from config import DENOMINACION, CUIT_REPRESENTANTE, AFIP_CONFIG, DOMICILIO
from dateutil import parser as date_parser
import json
import base64
import textwrap

# ==============================================================================
# --- LOGICA DE IMPRESION ESC/POS EN PYTHON ---
# ==============================================================================

# Constantes de Comandos ESC/POS
ESC = '\x1B'
LF = '\x0A'
GS = '\x1D'
CMD_INIT = ESC + '@'
CMD_CUT = GS + 'V' + '\x01'
CMD_ALIGN_CENTER = ESC + 'a' + '\x01'
CMD_ALIGN_LEFT = ESC + 'a' + '\x00'
CMD_FONT_NORMAL = ESC + '!' + '\x00'
CMD_FONT_DOUBLE_HW = ESC + '!' + '\x38'
CMD_FONT_DOUBLE_H = ESC + '!' + '\x10'
CMD_FONT_BOLD = ESC + '!' + '\x08'
CMD_FONT_INVERSE_ON = GS + 'B' + '\x01'
CMD_FONT_INVERSE_OFF = GS + 'B' + '\x00'


def _wrap_text_block(text, width):
    """Devuelve una lista de lineas ajustadas al ancho indicado.

    Rompe tambien palabras largas para evitar desbordes.

    Args:
        text (str): Texto a ajustar.
        width (int): Ancho maximo de linea.

    Returns:
        list: Lista de strings con las lineas ajustadas.
    """
    if not text:
        return []

    lines = []
    for paragraph in text.splitlines():
        cleaned = paragraph.strip()
        if not cleaned:
            lines.append('')
            continue
        wrapped = textwrap.wrap(
            cleaned,
            width=max(1, width),
            break_long_words=True,
            break_on_hyphens=False
        )
        lines.extend(wrapped or [''])
    return lines

def _safe_int(value, default=0):
    """Convierte un valor a int sin romper si viene vacio o None.

    Args:
        value (any): Valor a convertir.
        default (int, optional): Valor por defecto si falla la conversion. Defaults to 0.

    Returns:
        int: Valor convertido o default.
    """
    try:
        if isinstance(value, str) and not value.strip():
            return default
        return int(value)
    except (TypeError, ValueError):
        return default

def send_raw_to_printer(printer_name, raw_data_string):
    """Envia un string de comandos crudos a una impresora especifica en Windows.

    Args:
        printer_name (str): Nombre de la impresora en Windows.
        raw_data_string (str): Cadena de comandos ESC/POS.

    Raises:
        ImportError: Si pywin32 no esta instalado.
        ValueError: Si no se provee nombre de impresora.
        RuntimeError: Si falla la comunicacion con la impresora.

    Returns:
        bool: True si se envio correctamente.
    """
    if not win32print:
        raise ImportError("La libreria pywin32 no esta instalada o no se pudo importar.")
    if not printer_name:
        raise ValueError("No se ha configurado un nombre de impresora en config.json.")
    
    try:
        h_printer = win32print.OpenPrinter(printer_name)
        try:
            h_job = win32print.StartDocPrinter(h_printer, 1, ("Ticket de Venta", None, "RAW"))
            try:
                win32print.StartPagePrinter(h_printer)
                win32print.WritePrinter(h_printer, raw_data_string.encode('cp850', errors='replace'))
                win32print.EndPagePrinter(h_printer)
            finally:
                win32print.EndDocPrinter(h_printer)
        finally:
            win32print.ClosePrinter(h_printer)
        print(f"Datos enviados exitosamente a la impresora: {printer_name}")
        return True
    except Exception as e:
        print(f"ERROR al imprimir en '{printer_name}': {e}")
        raise RuntimeError(f"No se pudo comunicar con la impresora '{printer_name}'")

def build_qr_commands(qr_text: str) -> str:
    """Construye los comandos ESC/POS para generar un codigo QR.

    Sigue la especificacion de Epson (GS ( k functions 165, 167, 169, 180, 181).

    Args:
        qr_text (str): Cadena de texto a codificar en el QR.

    Returns:
        str: String con los comandos ESC/POS para el QR.
    """
    # Codificar el texto a bytes UTF-8
    qr_data_bytes = qr_text.encode("utf-8")
    data_len = len(qr_data_bytes)
    
    # Calcular pL y pH para Function 180 (length + 3 bytes para cn, fn, m)
    store_len = data_len + 3
    pL = store_len & 0xFF
    pH = (store_len >> 8) & 0xFF
    
    commands = []
    
    # Function 165: Select QR Code model
    # GS ( k pL pH cn fn n1 n2
    # pL=4, pH=0, cn=49(0x31), fn=65(0x41), n1=50(0x32)=model 2, n2=0
    commands.append(GS + "(k" + chr(4) + chr(0) + chr(0x31) + chr(0x41) + chr(0x32) + chr(0))
    
    # Function 167: Set module size
    # GS ( k pL pH cn fn n
    # pL=3, pH=0, cn=49(0x31), fn=67(0x43), n=tamano (1-16, default=3)
    # Usamos tamano 4 para buena legibilidad
    commands.append(GS + "(k" + chr(3) + chr(0) + chr(0x31) + chr(0x43) + chr(4))
    
    # Function 169: Set error correction level
    # GS ( k pL pH cn fn n
    # pL=3, pH=0, cn=49(0x31), fn=69(0x45), n=nivel
    # n=48(0x30)=L(7%), 49(0x31)=M(15%), 50(0x32)=Q(25%), 51(0x33)=H(30%)
    # Usamos M (15%) como balance entre recuperacion y densidad
    commands.append(GS + "(k" + chr(3) + chr(0) + chr(0x31) + chr(0x45) + chr(0x31))
    
    # Function 180: Store QR Code data
    # GS ( k pL pH cn fn m d1...dk
    # pL y pH calculados arriba, cn=49(0x31), fn=80(0x50), m=48(0x30)
    commands.append(
        GS + "(k" + chr(pL) + chr(pH) + chr(0x31) + chr(0x50) + chr(0x30) + qr_text
    )
    
    # Function 181: Print QR Code
    # GS ( k pL pH cn fn m
    # pL=3, pH=0, cn=49(0x31), fn=81(0x51), m=48(0x30)
    commands.append(GS + "(k" + chr(3) + chr(0) + chr(0x31) + chr(0x51) + chr(0x30))
    
    return "".join(commands)

def generate_fiscal_ticket_commands(invoice_data, afip_response, max_width=48):
    """Genera el string de comandos para el ticket fiscal, incluyendo CAE y QR.

    Args:
        invoice_data (dict): Datos de la solicitud de factura (request).
        afip_response (dict): Respuesta completa de AFIP.
        max_width (int, optional): Ancho del ticket en caracteres. Defaults to 48.

    Returns:
        str: Comandos ESC/POS listos para imprimir.
    """
    
    # --- Extraccion de Datos ---
    merchant_name = DENOMINACION
    merchant_cuit = f"CUIT: {CUIT_REPRESENTANTE}"
    merchant_ing_brutos = f"INGR. BRUTOS: {AFIP_CONFIG.get('ingresos_brutos', 'N/A')}"
    merchant_address = DOMICILIO
    
    fe_req = invoice_data['FeCAEReq']
    cab_req = fe_req['FeCabReq']
    det_req = fe_req['FeDetReq']
    
    invoice_type_name = "FACTURA C"
    buyer_vat = "A CONSUMIDOR FINAL"
    
    items = det_req.get('Items', [])
    total = det_req.get('ImpTotal', 0.0)
    
    result_data = (
        afip_response.get("Response", {})
        .get("Envelope", {})
        .get("Body", {})
        .get("FECAESolicitarResponse", {})
        .get("FECAESolicitarResult", {})
    )
    cab_resp = result_data.get('FeCabResp', {})
    det_resp_data = result_data.get('FeDetResp', {}).get('FECAEDetResponse')
    if isinstance(det_resp_data, list):
        det_resp = det_resp_data[0] if det_resp_data else {}
    elif isinstance(det_resp_data, dict):
        det_resp = det_resp_data
    else:
        det_resp = {}
    
    pto_vta_value = cab_resp.get('PtoVta')
    if pto_vta_value is None:
        pto_vta_value = cab_req.get('PtoVta', 0)
    point_of_sale = str(pto_vta_value).zfill(5)
    cbte_tipo = (cab_resp.get('CbteTipo') or cab_req.get('CbteTipo') or 0)
    
    ticket_number = str(det_resp.get('CbteDesde') or det_req.get('CbteDesde') or 0).zfill(8)
    cae = det_resp.get('CAE') or det_resp.get('Cae') or 'N/A'
    cae_vto_raw = det_resp.get('CAEFchVto') or det_resp.get('CaeFchVto') or ''
    
    try:
        parsed_date = date_parser.parse(cae_vto_raw)
        cae_vto = parsed_date.strftime('%d/%m/%Y')
    except (ValueError, TypeError):
        cae_vto = 'N/A'

    now = datetime.datetime.now()
    fecha_cbte_raw = det_resp.get('CbteFch') or det_req.get('CbteFch')
    cbte_date = None
    if fecha_cbte_raw:
        try:
            cbte_date = datetime.datetime.strptime(str(fecha_cbte_raw), "%Y%m%d")
        except ValueError:
            cbte_date = None
    proceso_raw = cab_resp.get('FchProceso')
    proceso_dt = None
    if proceso_raw:
        try:
            proceso_dt = datetime.datetime.strptime(str(proceso_raw), "%Y%m%d%H%M%S")
        except ValueError:
            proceso_dt = None
    
    date_str = (cbte_date or proceso_dt or now).strftime('%d/%m/%Y')
    time_str = (proceso_dt or now).strftime('%H:%M')

    # --- Generacion de Comandos ESC/POS ---
    separator = '-' * max_width + LF
    
    cmds = [CMD_INIT, CMD_ALIGN_LEFT]
    cmds.append(CMD_FONT_BOLD + f"* {merchant_name} *" + LF)
    cmds.append(CMD_FONT_NORMAL)
    cmds.append(f"{merchant_cuit}" + LF)
    cmds.append(f"{merchant_ing_brutos}" + LF)
    cmds.append(f"{merchant_address}" + LF)
    cmds.append(f"MONOTRIBUTISTA" + LF)
    cmds.append(f"{buyer_vat}" + LF)
    cmds.append(separator)

    cmds.append(CMD_ALIGN_LEFT)
    line1_left = f"P.V.: {point_of_sale}"
    line1_right = f"{date_str} {time_str}"
    cmds.append(line1_left + ' ' * (max_width - len(line1_left) - len(line1_right)) + line1_right + LF)
    
    line2_left = invoice_type_name
    line2_right = f"NRO: {ticket_number}"
    cmds.append(CMD_FONT_BOLD + line2_left + ' ' * (max_width - len(line2_left) - len(line2_right)) + line2_right + LF + CMD_FONT_NORMAL)
    cmds.append(separator)

    for item in items:
        item_total_str = f"${item.get('Importe', 0):,.2f}"
        producto_texto = f"{item.get('Cantidad', 1)} {item.get('Descripcion', 'Producto')}"
        producto_truncado = producto_texto[:max_width - len(item_total_str) - 1]
        espacios = ' ' * (max_width - len(producto_truncado) - len(item_total_str))
        cmds.append(producto_truncado + espacios + item_total_str + LF)
    
    cmds.append(separator)
    
    cmds.append(CMD_FONT_DOUBLE_H + CMD_FONT_BOLD)
    total_label = "TOTAL:"
    total_value = f"${total:,.2f}"
    padding_total = ' ' * (max_width - len(total_label) - len(total_value))
    cmds.append(total_label + padding_total + total_value + LF)
    cmds.append(CMD_FONT_NORMAL + separator)
    cmds.append(CMD_ALIGN_CENTER)
    cmds.append(f"CAE N°: {cae}" + LF)
    cmds.append(f"Vto. CAE: {cae_vto}" + LF)
    cmds.append(separator)

    try:
        fecha_comprobante_fmt = (cbte_date or now).strftime("%Y-%m-%d")
        doc_tipo = det_resp.get('DocTipo') or det_req.get('DocTipo')
        doc_nro = det_resp.get('DocNro') or det_req.get('DocNro')
        qr_code_data = {
            'ver': 1,
            'fecha': fecha_comprobante_fmt,
            'cuit': _safe_int(CUIT_REPRESENTANTE),
            'ptoVta': _safe_int(cab_resp.get('PtoVta') or cab_req.get('PtoVta')),
            'tipoCmp': _safe_int(cbte_tipo),
            'nroCmp': _safe_int(ticket_number),
            'importe': det_req.get('ImpTotal', 0.0),
            'moneda': det_req.get('MonId', 'PES'),
            'ctz': det_req.get('MonCotiz', 1.0),
            'tipoDocRec': _safe_int(doc_tipo, 99),
            'nroDocRec': _safe_int(doc_nro),
            'tipoCodAut': 'E', # 'E' para CAE
            'codAut': _safe_int(cae)
        }

        json_data = json.dumps(qr_code_data, separators=(',', ':'))
        base64_data = base64.urlsafe_b64encode(json_data.encode('utf-8')).decode('utf-8')
        qr_code_text = 'https://www.afip.gob.ar/fe/qr/?p=' + base64_data

        cmds.append(build_qr_commands(qr_code_text))
        cmds.append(LF)

    except Exception as e:
        print(f"ERROR al generar el QR: {e}")
        cmds.append(CMD_ALIGN_CENTER + "Error al generar QR" + LF)
    
    cmds.append(CMD_FONT_BOLD + "Comprobante emitido en linea" + LF)
    
    cmds.extend([LF*3, CMD_CUT])
    return "".join(cmds)
