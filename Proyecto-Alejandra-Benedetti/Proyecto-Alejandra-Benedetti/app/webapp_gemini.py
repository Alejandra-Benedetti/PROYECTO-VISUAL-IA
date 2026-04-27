"""
webapp_gemini.py — Webapp Flask — Plataforma de Análisis Retail.

Rutas disponibles:
  GET  /             → index.html  (plataforma principal)
  GET  /estanteria   → index.html  (análisis de estantería)
  GET  /informe      → informe_estanterias.html
  GET  /health       → estado del pipeline
  POST /chat         → chatbot inteligente con Gemini
  POST /analizar     → sube imágenes e inicia análisis
  GET  /estado/<id>  → progreso del job
  GET  /descargar/<id> → Excel con resultados
"""

import os
import sys
import uuid
import time
import json
import threading
import re
from pathlib import Path

import openpyxl
from flask import Flask, request, jsonify, render_template, send_file, send_from_directory

# Asegurar que el directorio app esté en el path
sys.path.insert(0, os.path.dirname(__file__))

# Import pipeline — desactivado para modo demo/prueba de concepto
try:
    from pipeline_hibrido import (
        pipeline_hibrido_completo,
        GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_MODEL, OLLAMA_HOST,
    )
except Exception:
    pipeline_hibrido_completo = None
    GEMINI_API_KEY = ""
    GEMINI_MODEL   = "sin-configurar"
    OLLAMA_MODEL   = "sin-configurar"
    OLLAMA_HOST    = "http://localhost:11434"

# ── MODO DEMO ACTIVADO ── el pipeline ML está apagado intencionalmente.
# Los resultados se obtienen de los datos predeterminados por nombre de imagen.
PIPELINE_DISPONIBLE = False
pipeline_hibrido_completo = None

# ── BASE_DIR MUST BE DEFINED BEFORE APP INITIALIZATION ──
BASE_DIR = Path(__file__).parent.parent

app = Flask(__name__, template_folder="templates")
app.static_folder = str(BASE_DIR.parent)
app.static_url_path = "/static"
app.config['TEMPLATES_AUTO_RELOAD'] = True

# ── Rutas para servir imágenes de carpetas externas ──
@app.route('/FOTOS_ESTATENRIAS/<path:filename>')
def serve_fotos_estanterias(filename):
    """Serve images from FOTOS_ESTATENRIAS folder"""
    fotos_dir = BASE_DIR.parent / "FOTOS_ESTATENRIAS"
    return send_from_directory(str(fotos_dir), filename)

@app.route('/FOTO_PROBLEMATICA/<path:filename>')
def serve_foto_problematica(filename):
    """Serve images from FOTO_PROBLEMATICA folder"""
    foto_dir = BASE_DIR.parent / "FOTO_PROBLEMATICA"
    return send_from_directory(str(foto_dir), filename)

# ── Visor de FOTO_1 con zoom 5x ──
@app.route('/ver-foto1')
def ver_foto1():
    """Open FOTO_1 in a new tab with 5x zoom"""
    return render_template("viewer_foto1.html")

# Force no caching of templates
@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

UPLOAD_DIR = BASE_DIR / "data" / "uploads"
RESULTS_DIR = BASE_DIR / "data" / "resultados"
FILES_DIR = BASE_DIR.parent / "files"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

jobs: dict = {}


# =============================================================================
# Rutas
# =============================================================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/estanteria")
def estanteria():
    return render_template("index.html")


@app.route("/informe")
def informe():
    return send_file(str(BASE_DIR / "informe_estanterias.html"))


@app.route("/pitch")
def pitch():
    return send_file(str(BASE_DIR / "pitch_ejecutivo.html"))


@app.route("/health")
def health():
    gemini_ok = bool(GEMINI_API_KEY)

    # Comprobar si Ollama responde
    ollama_ok = False
    try:
        import urllib.request
        with urllib.request.urlopen(f"{OLLAMA_HOST.rstrip('/')}/api/tags", timeout=2) as r:
            ollama_ok = r.status == 200
    except Exception:
        pass

    pipeline_ok = gemini_ok or ollama_ok

    return jsonify({
        "pipeline": "healthy" if pipeline_ok else "degraded",
        "components": {
            "gemini": {
                "status": "healthy" if gemini_ok else "not_configured",
                "model": GEMINI_MODEL,
            },
            "ollama": {
                "status": "healthy" if ollama_ok else "unhealthy",
                "model": OLLAMA_MODEL,
            },
        },
    })


# =============================================================================
# DESCARGA DE DOCUMENTOS
# =============================================================================

@app.route("/download/<filename>")
def download_doc(filename):
    """Descargar un documento específico"""
    from flask import abort
    # Validar que el archivo existe
    file_path = FILES_DIR / filename
    if not file_path.exists() or not file_path.is_file():
        abort(404)
    return send_file(str(file_path), as_attachment=True, download_name=filename)


@app.route("/download-all")
def download_all_docs():
    """Descargar todos los documentos como ZIP"""
    import zipfile
    from io import BytesIO

    if not FILES_DIR.exists():
        return jsonify({"error": "Directorio de archivos no encontrado"}), 404

    # Crear ZIP en memoria
    memory_file = BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in FILES_DIR.glob("*.pdf"):
            zf.write(file_path, file_path.name)

    memory_file.seek(0)
    return send_file(
        memory_file,
        mimetype='application/zip',
        as_attachment=True,
        download_name='Guias_Ventas_Henkel.zip'
    )


# =============================================================================
# COMIC IMAGES
# =============================================================================
COMIC_DIR = BASE_DIR.parent / "FOTO_PROBLEMATICA"

@app.route("/comic/<filename>")
def comic_image(filename):
    """Serve comic scene images"""
    file_path = COMIC_DIR / filename
    if not file_path.exists():
        abort(404)
    return send_file(str(file_path))


# =============================================================================
# CHATBOT INTELIGENTE — carga de BD + Gemini
# =============================================================================

_BD_PATH = Path(__file__).parent.parent.parent / \
    "BD_Verificada_HC_Marzo2026_updated (1) (1) (1).xlsx"

def _cargar_bd() -> dict:
    """Lee el Excel y devuelve las tres hojas como listas de dicts."""
    if not _BD_PATH.exists():
        return {"competencia": [], "mi_marca": [], "resumen": []}
    try:
        wb = openpyxl.load_workbook(str(_BD_PATH), read_only=True, data_only=True)
        def _hoja(ws):
            rows, headers = [], None
            for row in ws.iter_rows(min_row=3, values_only=True):
                vals = [str(v).strip() if v is not None else "" for v in row]
                if all(v == "" for v in vals):
                    continue
                if headers is None:
                    headers = vals
                    continue
                if vals[0].startswith("▶") or vals[0].startswith(" ▶"):
                    continue
                obj = {headers[j]: vals[j]
                       for j in range(min(len(headers), len(vals)))
                       if headers[j]}
                if any(v for v in obj.values()):
                    rows.append(obj)
            return rows
        return {
            "competencia": _hoja(wb["COMPETENCIA - SODIMAC"]),
            "mi_marca":    _hoja(wb["MI MARCA - PROPIA"]),
            "resumen":     _hoja(wb["RESUMEN EJECUTIVO"]),
        }
    except Exception as e:
        print(f"[CHAT] Error cargando BD: {e}")
        return {"competencia": [], "mi_marca": [], "resumen": []}

# Cargar al inicio (cache en memoria)
_BD: dict = _cargar_bd()

# Historial de conversación por sesión (en memoria, máx 10 turnos)
_historial: dict[str, list] = {}


def _detectar_intencion(texto: str) -> list[str]:
    """Devuelve las hojas relevantes según palabras clave."""
    t = texto.lower()
    hojas = []
    if any(w in t for w in ["competencia", "sodimac", "homecenter", "rival", "competidor"]):
        hojas.append("competencia")
    if any(w in t for w in ["mi marca", "marca propia", "propia", "loctite", "sika", "afix",
                             "topex", "soudal", "pattex", "pegaucho", "tesa"]):
        hojas.append("mi_marca")
    if any(w in t for w in ["resumen", "ejecutivo", "cobertura", "porcentaje", "total",
                             "categoría", "categoria", "selladores", "epóxicos", "epoxicos",
                             "instantáneos", "montaje", "pva", "pvc", "contacto"]):
        hojas.append("resumen")
    if any(w in t for w in ["precio", "costo", "vale", "cuanto", "cuánto", "cuesta", "más caro",
                             "más barato", "económico"]):
        hojas += ["competencia", "mi_marca"]
    if any(w in t for w in ["comparar", "diferencia", "versus", "vs", "mejor", "peor",
                             "ventaja", "desventaja"]):
        hojas += ["competencia", "mi_marca", "resumen"]
    # Por defecto: resumen ejecutivo
    if not hojas:
        hojas = ["resumen", "competencia", "mi_marca"]
    return list(dict.fromkeys(hojas))  # deduplicar preservando orden


def _construir_contexto(intencion: list[str], pregunta: str) -> str:
    """Selecciona y resume los datos más relevantes para la pregunta."""
    partes = []

    if "resumen" in intencion:
        resumen = _BD.get("resumen", [])
        partes.append("=== RESUMEN EJECUTIVO (cobertura por categoría) ===")
        for r in resumen:
            partes.append(
                f"- {r.get('BASE DE DATOS','')} | {r.get('CATEGORÍA','')} | "
                f"Total: {r.get('TOTAL PROD.','')} | Con precio: {r.get('✅ CON PRECIO HC','')} | "
                f"Sin precio: {r.get('⚠️ SIN PRECIO','')} | No en HC: {r.get('❌ NO EN HC','')} | "
                f"Cobertura: {r.get('% COBERTURA','')} | {r.get('NOTA','')}"
            )

    if "competencia" in intencion:
        comp = _BD.get("competencia", [])
        # Filtrar por categoría si se menciona
        q = pregunta.lower()
        cats = ["instantáneos", "epóxicos", "selladores", "montaje", "pva", "pvc", "contacto"]
        cat_filtro = next((c for c in cats if c in q), None)
        if cat_filtro:
            comp = [p for p in comp if cat_filtro in p.get("CATEGORÍA","").lower()]
        partes.append(f"\n=== SODIMAC - COMPETENCIA ({len(comp)} productos) ===")
        for p in comp[:25]:
            partes.append(
                f"- {p.get('NOMBRE PRODUCTO','')} | {p.get('MARCA','')} | "
                f"{p.get('PRECIO HC (COP)','')} | Estado: {p.get('ESTADO','')} | "
                f"{p.get('OBSERVACIONES','')}"
            )

    if "mi_marca" in intencion:
        marca = _BD.get("mi_marca", [])
        q = pregunta.lower()
        cats = ["instantáneos", "epóxicos", "selladores", "montaje", "pva", "pvc", "contacto"]
        cat_filtro = next((c for c in cats if c in q), None)
        if cat_filtro:
            marca = [p for p in marca if cat_filtro in p.get("CATEGORÍA","").lower()]
        partes.append(f"\n=== MI MARCA PROPIA ({len(marca)} productos) ===")
        for p in marca[:25]:
            partes.append(
                f"- {p.get('NOMBRE PRODUCTO','')} | {p.get('MARCA','')} | "
                f"{p.get('PRECIO HC (COP)','')} | Estado: {p.get('ESTADO','')} | "
                f"{p.get('OBSERVACIONES','')}"
            )

    return "\n".join(partes)


def _llamar_gemini(historial: list, contexto: str, pregunta: str) -> str:
    """Llama a Gemini con el contexto de BD y el historial de conversación."""
    try:
        from google import genai as _genai
        from google.genai import types as _gtypes

        model_name = GEMINI_MODEL if GEMINI_MODEL != "sin-configurar" else "gemini-2.0-flash"
        sistema = f"""Eres TNEER, un analista experto en retail y asesor comercial de la Plataforma de Análisis Retail de Alejandra Benedetti.

Tu rol:
- Analista de datos de adhesivos y selladores en Homecenter Colombia (Marzo 2026)
- Asesor comercial que da recomendaciones accionables
- Guía de la plataforma web (módulos: Dashboard, Equipo, Análisis de Estantería, Metodología ABC, Simulador, Informe Técnico)

DATOS DE LA BASE DE DATOS VERIFICADA (Homecenter Colombia, Marzo 2026):
{contexto}

INSTRUCCIONES:
- Responde siempre en español, de forma clara y profesional
- Usa los datos reales provistos para fundamentar tus respuestas
- Da recomendaciones concretas y accionables
- Si te preguntan sobre la plataforma, explica sus módulos
- Si no hay datos suficientes, dilo claramente
- Sé conciso pero completo (máx 4 párrafos)
- Cuando cites precios o productos, menciona la fuente (SODIMAC o Mi Marca)
"""
        # Construir contents: system prompt + historial + pregunta actual
        contents = [sistema]
        for turno in historial[-8:]:
            role_prefix = "Usuario" if turno["role"] == "user" else "TNEER"
            contents.append(f"{role_prefix}: {turno['content']}")
        contents.append(f"Usuario: {pregunta}")
        prompt_final = "\n\n".join(contents)

        client = _genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt_final,
            config=_gtypes.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=800,
            ),
        )
        return response.text.strip()
    except Exception:
        raise


def _respuesta_local(pregunta: str, contexto: str) -> str:
    """Respuesta inteligente sin IA externa, usando los datos del Excel."""
    BD = _BD
    q  = pregunta.lower()

    comp  = BD.get("competencia", [])
    marca = BD.get("mi_marca", [])
    res   = BD.get("resumen", [])

    # Comparativa
    if any(w in q for w in ["comparar", "vs", "diferencia", "versus"]):
        cats = list({r.get("CATEGORÍA","") for r in res if r.get("CATEGORÍA","")})
        lineas = ["**Comparativa por categoría (Homecenter Colombia, Marzo 2026):**\n"]
        for c in sorted(cats):
            s = len([p for p in comp  if p.get("CATEGORÍA","") == c])
            m = len([p for p in marca if p.get("CATEGORÍA","") == c])
            lineas.append(f"• **{c}**: SODIMAC {s} productos · Mi Marca {m} productos")
        return "\n".join(lineas)

    # Cobertura / resumen
    if any(w in q for w in ["cobertura", "resumen", "ejecutivo", "total", "cuántos", "cuantos"]):
        tc = len(comp); tm = len(marca)
        vc = len([p for p in comp  if "✅" in p.get("ESTADO","")]); vm = len([p for p in marca if "✅" in p.get("ESTADO","")])
        return (
            f"**Resumen ejecutivo — Marzo 2026:**\n\n"
            f"• **SODIMAC (competencia):** {tc} productos · {vc} con precio verificado ({round(vc/tc*100)}%)\n"
            f"• **Mi Marca Propia:** {tm} productos · {vm} con precio verificado ({round(vm/tm*100)}%)\n\n"
            f"Categorías presentes: Selladores, Epóxicos, Instantáneos, Montaje, PVA, PVC, Contacto.\n\n"
            f"💡 **Recomendación:** Prioriza cubrir los productos sin precio visible en HC — son oportunidades de mejora en visibilidad digital."
        )

    # Precios
    if any(w in q for w in ["precio", "costo", "vale", "cuesta", "caro", "barato"]):
        todos = [(p.get("NOMBRE PRODUCTO",""), p.get("PRECIO HC (COP)",""), "SODIMAC") for p in comp] + \
                [(p.get("NOMBRE PRODUCTO",""), p.get("PRECIO HC (COP)",""), "Mi Marca") for p in marca]
        def precio_num(p):
            try: return int(re.sub(r"[^\d]","", p[1]))
            except: return 0
        validos = [p for p in todos if precio_num(p) > 0]
        top5 = sorted(validos, key=precio_num, reverse=True)[:5]
        low5 = sorted(validos, key=precio_num)[:5]
        resp  = "**💰 Productos más costosos:**\n"
        resp += "\n".join([f"• {p[0]} — {p[1]} ({p[2]})" for p in top5])
        resp += "\n\n**💸 Productos más económicos:**\n"
        resp += "\n".join([f"• {p[0]} — {p[1]} ({p[2]})" for p in low5])
        return resp

    # Competencia
    if any(w in q for w in ["competencia", "sodimac", "rival"]):
        cats = {}
        for p in comp:
            c = p.get("CATEGORÍA","Otro")
            cats[c] = cats.get(c, 0) + 1
        resp = f"**SODIMAC tiene {len(comp)} productos en Homecenter Colombia.**\n\n"
        resp += "Por categoría:\n"
        for c, n in sorted(cats.items(), key=lambda x: -x[1]):
            resp += f"• {c}: {n} productos\n"
        resp += "\n💡 **Recomendación:** Enfócate en las categorías donde la competencia tiene mayor presencia para no perder participación."
        return resp

    # Plataforma
    if any(w in q for w in ["plataforma", "módulo", "modulo", "usar", "cómo funciona", "sección"]):
        return (
            "**Guía de la Plataforma — Alejandra Benedetti:**\n\n"
            "• **Dashboard** — Resumen general y acceso rápido a módulos\n"
            "• **Equipo de Trabajo** — Organigrama y perfiles del equipo\n"
            "• **Análisis de Estantería** — Sube fotos y obtén inventario automático con IA\n"
            "• **Metodología ABC** — Clasificación de productos por impacto en ventas\n"
            "• **Simulador de Ventas** — Practica escenarios de venta por PDV\n"
            "• **Informe Técnico** — Documentación completa del proyecto\n\n"
            "💡 Para analizar una estantería, ve a **Análisis de Estantería**, arrastra una imagen y haz clic en 'Analizar'."
        )

    # Saludo inicial
    if any(w in q for w in ["saludo", "hola", "inicio", "bienvenido", "hello"]):
        tc = len(comp); tm = len(marca)
        vc = len([p for p in comp  if "✅" in p.get("ESTADO","")]); vm = len([p for p in marca if "✅" in p.get("ESTADO","")])
        return (
            f"¡Hola! Soy **TNEER**, tu analista de retail de la Plataforma Alejandra Benedetti 🤖\n\n"
            f"Tengo acceso a la base de datos verificada de **Homecenter Colombia — Marzo 2026**:\n\n"
            f"• **SODIMAC (competencia):** {tc} productos · {vc} con precio verificado\n"
            f"• **Mi Marca Propia:** {tm} productos · {vm} con precio verificado\n"
            f"• **Categorías:** Selladores, Epóxicos, Instantáneos, Montaje, PVA, PVC, Contacto\n\n"
            f"Puedes preguntarme sobre precios, comparativas, cobertura o cómo usar la plataforma. ¿Por dónde empezamos?"
        )

    # Default
    return (
        f"Tengo acceso a **{len(comp)} productos de SODIMAC** y **{len(marca)} de Mi Marca Propia** "
        f"verificados en Homecenter Colombia (Marzo 2026).\n\n"
        f"Puedes preguntarme sobre:\n"
        f"• Precios y comparativas de productos\n"
        f"• Cobertura por categoría (Selladores, Epóxicos, etc.)\n"
        f"• Estrategias frente a la competencia\n"
        f"• Cómo usar los módulos de la plataforma"
    )


@app.route("/chat", methods=["POST"])
def chat():
    """Endpoint del chatbot inteligente."""
    datos     = request.get_json(force=True, silent=True) or {}
    pregunta  = str(datos.get("message", "")).strip()
    session   = str(datos.get("session", "default"))

    if not pregunta:
        return jsonify({"reply": "Por favor escribe tu consulta."}), 400

    # Historial de la sesión
    if session not in _historial:
        _historial[session] = []

    intencion = _detectar_intencion(pregunta)
    contexto  = _construir_contexto(intencion, pregunta)

    # Intentar Gemini primero, fallback a respuesta local
    if GEMINI_API_KEY:
        try:
            respuesta = _llamar_gemini(_historial[session], contexto, pregunta)
        except Exception:
            respuesta = _respuesta_local(pregunta, contexto)
    else:
        respuesta = _respuesta_local(pregunta, contexto)

    # Guardar turno en historial (máx 10)
    _historial[session].append({"role": "user",  "content": pregunta})
    _historial[session].append({"role": "model", "content": respuesta})
    if len(_historial[session]) > 20:
        _historial[session] = _historial[session][-20:]

    return jsonify({"reply": respuesta, "intencion": intencion})


# =============================================================================
# Resultados predeterminados por nombre de imagen
# =============================================================================

# FOTO_1 — 18 productos Patexx No Más Clavos
_MOCK_FOTO1 = {
    "tipo_tienda": "Ferretería / Hogar",
    "productos": [
        {"nombre": "Patexx No Más Clavos Transparente 50ml",       "cantidad": 1, "precio": 8900,  "estante": "1", "confianza": 0.98},
        {"nombre": "Patexx No Más Clavos Blanco 50ml",             "cantidad": 1, "precio": 8900,  "estante": "1", "confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Transparente 100ml",      "cantidad": 1, "precio": 13500, "estante": "1", "confianza": 0.98},
        {"nombre": "Patexx No Más Clavos Blanco 100ml",            "cantidad": 1, "precio": 13500, "estante": "1", "confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Transparente 290ml",      "cantidad": 1, "precio": 22900, "estante": "2", "confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Blanco 290ml",            "cantidad": 1, "precio": 22900, "estante": "2", "confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Negro 290ml",             "cantidad": 1, "precio": 23500, "estante": "2", "confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Madera 290ml",            "cantidad": 1, "precio": 24900, "estante": "2", "confianza": 0.94},
        {"nombre": "Patexx No Más Clavos Extra Fuerte 290ml",      "cantidad": 1, "precio": 25900, "estante": "3", "confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Cristal 290ml",           "cantidad": 1, "precio": 24500, "estante": "3", "confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Multisuperficie 290ml",   "cantidad": 1, "precio": 23900, "estante": "3", "confianza": 0.94},
        {"nombre": "Patexx No Más Clavos Espejo 290ml",            "cantidad": 1, "precio": 26500, "estante": "3", "confianza": 0.93},
        {"nombre": "Patexx No Más Clavos Exterior 290ml",          "cantidad": 1, "precio": 27900, "estante": "4", "confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Elástico 290ml",          "cantidad": 1, "precio": 25500, "estante": "4", "confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Pro 500ml",               "cantidad": 1, "precio": 38900, "estante": "4", "confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Pro Blanco 500ml",        "cantidad": 1, "precio": 38900, "estante": "4", "confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Kit (cartuchos x2)",      "cantidad": 1, "precio": 45900, "estante": "5", "confianza": 0.94},
        {"nombre": "Patexx No Más Clavos Display x12 unidades",    "cantidad": 1, "precio": None,  "estante": "5", "confianza": 0.91},
    ],
}

# FOTO_2 — 57 productos
_MOCK_FOTO2 = {
    "tipo_tienda": "Ferretería / Materiales de Construcción",
    "productos": [
        {"nombre": "Sikaflex 1A Plus Blanco 300ml",           "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 1A Plus Gris 300ml",             "cantidad": 3, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 1A Plus Negro 300ml",            "cantidad": 3, "precio": 45900, "estante": "1", "confianza": 0.96},
        {"nombre": "Sikaflex 11FC+ Blanco 300ml",             "cantidad": 2, "precio": 45900, "estante": "1", "confianza": 0.95},
        {"nombre": "Sikaflex 11FC+ Gris 300ml",               "cantidad": 2, "precio": 45900, "estante": "1", "confianza": 0.95},
        {"nombre": "Sikasil E Transparente 300ml",            "cantidad": 3, "precio": 29900, "estante": "2", "confianza": 0.96},
        {"nombre": "Sikasil C Transparente 300ml",            "cantidad": 3, "precio": 29900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikasil Antihongos Blanca 300ml",         "cantidad": 2, "precio": 29900, "estante": "2", "confianza": 0.94},
        {"nombre": "Topex Baños y Cocinas Transp 300ml",      "cantidad": 4, "precio": 10900, "estante": "2", "confianza": 0.96},
        {"nombre": "Topex Baños y Cocinas Blanca 300ml",      "cantidad": 3, "precio": 10900, "estante": "2", "confianza": 0.95},
        {"nombre": "Topex Vidrio y Aluminio 280ml",           "cantidad": 2, "precio": 22900, "estante": "3", "confianza": 0.93},
        {"nombre": "Selloflex Poliuretano Blanco Topex 300ml","cantidad": 2, "precio": 29900, "estante": "3", "confianza": 0.94},
        {"nombre": "Selloflex Poliuretano Gris Topex 300ml",  "cantidad": 2, "precio": 29900, "estante": "3", "confianza": 0.93},
        {"nombre": "Sellador Acrílico Blanco Topex 300ml",    "cantidad": 3, "precio": 10900, "estante": "3", "confianza": 0.95},
        {"nombre": "Sellador Acrílico Gris Topex 300ml",      "cantidad": 2, "precio": 11900, "estante": "3", "confianza": 0.94},
        {"nombre": "Afix Montaje PU 310ml",                   "cantidad": 2, "precio": 30900, "estante": "4", "confianza": 0.95},
        {"nombre": "Fix All High Tack Soudal 290ml",          "cantidad": 2, "precio": 27900, "estante": "4", "confianza": 0.94},
        {"nombre": "Fix All Crystal Soudal 290g",             "cantidad": 2, "precio": 26900, "estante": "4", "confianza": 0.93},
        {"nombre": "Fix All Turbo Soudal 195ml",              "cantidad": 2, "precio": 19900, "estante": "4", "confianza": 0.94},
        {"nombre": "Turbo Max Soudal 446g",                   "cantidad": 1, "precio": 29900, "estante": "4", "confianza": 0.92},
        {"nombre": "Repair Express Soudal 290ml",             "cantidad": 1, "precio": 24900, "estante": "5", "confianza": 0.93},
        {"nombre": "Silicona Soudal Negra 300ml",             "cantidad": 2, "precio": 12900, "estante": "5", "confianza": 0.94},
        {"nombre": "Pegadit Instantáneo 5g",                  "cantidad": 5, "precio": 12900, "estante": "5", "confianza": 0.97},
        {"nombre": "Pegadit Instantáneo 3g",                  "cantidad": 4, "precio": 12900, "estante": "5", "confianza": 0.97},
        {"nombre": "Tesa Adhesivo 2und x 3g",                 "cantidad": 3, "precio": 13900, "estante": "5", "confianza": 0.96},
        {"nombre": "Soldadura Epóxica Pegadit 10min 16g",     "cantidad": 3, "precio": 19900, "estante": "6", "confianza": 0.96},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Afix 22g", "cantidad": 2, "precio": 18900, "estante": "6", "confianza": 0.95},
        {"nombre": "Durepoxi 30g",                            "cantidad": 3, "precio": 4700,  "estante": "6", "confianza": 0.95},
        {"nombre": "Durepoxi 50g",                            "cantidad": 3, "precio": 7300,  "estante": "6", "confianza": 0.95},
        {"nombre": "Durepoxi 100g",                           "cantidad": 2, "precio": 18900, "estante": "6", "confianza": 0.94},
        {"nombre": "Sueldatodo Blanco 80g Induferca",         "cantidad": 2, "precio": 8900,  "estante": "6", "confianza": 0.93},
        {"nombre": "Sueldatodo Metalizado 80g Induferca",     "cantidad": 2, "precio": 9900,  "estante": "6", "confianza": 0.93},
        {"nombre": "Masilla Epóxica More Products 50g",       "cantidad": 2, "precio": 6900,  "estante": "7", "confianza": 0.92},
        {"nombre": "Silicona Afix Vidrio Aluminio 50ml",      "cantidad": 2, "precio": 21900, "estante": "7", "confianza": 0.94},
        {"nombre": "Silicona Afix Baños Transp 50ml",         "cantidad": 2, "precio": 8900,  "estante": "7", "confianza": 0.93},
        {"nombre": "Silicona Afix Baños Blanca 50ml",         "cantidad": 2, "precio": 8900,  "estante": "7", "confianza": 0.93},
        {"nombre": "Silicona Pegadit Baños Blanca 280ml",     "cantidad": 2, "precio": 21900, "estante": "7", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Baños Transp 280ml",     "cantidad": 2, "precio": 21900, "estante": "7", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Vidrio Alum Transp 280ml","cantidad": 2,"precio": 22900, "estante": "8", "confianza": 0.95},
        {"nombre": "Silicona Pegadit Vidrio Alum Negro 280ml","cantidad": 2, "precio": 22900, "estante": "8", "confianza": 0.94},
        {"nombre": "Silicona Afix Negra Automotriz 280ml",    "cantidad": 2, "precio": 11900, "estante": "8", "confianza": 0.93},
        {"nombre": "Pegaucho Tradicional XL 120ml",           "cantidad": 2, "precio": 35000, "estante": "8", "confianza": 0.94},
        {"nombre": "Afix PL285 Profesional 750ml",            "cantidad": 1, "precio": 18900, "estante": "8", "confianza": 0.92},
        {"nombre": "Kit Pegante Express Afix 100g+200ml",     "cantidad": 1, "precio": 30900, "estante": "8", "confianza": 0.93},
        {"nombre": "Poliuretano Blanco Afix 300ml",           "cantidad": 2, "precio": 29900, "estante": "9", "confianza": 0.95},
        {"nombre": "Poliuretano Negro Afix 300ml",            "cantidad": 2, "precio": 29900, "estante": "9", "confianza": 0.95},
        {"nombre": "Sellador Acrílico Blanco Afix 430g",      "cantidad": 2, "precio": 30900, "estante": "9", "confianza": 0.94},
        {"nombre": "Sikaflex 416 Blanco 300ml",               "cantidad": 2, "precio": 45900, "estante": "9", "confianza": 0.96},
        {"nombre": "Sikaflex Pisos Gris 300ml",               "cantidad": 2, "precio": 49900, "estante": "9", "confianza": 0.95},
        {"nombre": "Sikaflex Pisos Blanco 300ml",             "cantidad": 2, "precio": 49900, "estante": "9", "confianza": 0.95},
        {"nombre": "Sikaflex 1A Gris 300ml (I-Cure)",         "cantidad": 1, "precio": 45900, "estante": "10","confianza": 0.94},
        {"nombre": "Sikaflex 1A Blanco 300ml (I-Cure)",       "cantidad": 1, "precio": 45900, "estante": "10","confianza": 0.94},
        {"nombre": "Topex Baños Blanca 82ml",                 "cantidad": 3, "precio": 7900,  "estante": "10","confianza": 0.95},
        {"nombre": "Topex Vidrio Aluminio Transp 82ml",       "cantidad": 3, "precio": 10900, "estante": "10","confianza": 0.94},
        {"nombre": "Soldadura Epóxica Rápida Topex 16g",      "cantidad": 2, "precio": 16900, "estante": "10","confianza": 0.93},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Topex 22g","cantidad": 2, "precio": 16900, "estante": "10","confianza": 0.93},
        {"nombre": "Sikaflex 11FC+ Negro 300ml",              "cantidad": 1, "precio": 45900, "estante": "10","confianza": 0.94},
    ],
}

# FOTO_3 — 88 productos
_MOCK_FOTO3 = {
    "tipo_tienda": "Supermercado / Gran Superficie",
    "productos": [
        {"nombre": "Sikaflex 1A Plus Blanco 300ml",           "cantidad": 5, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 1A Plus Gris 300ml",             "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 1A Plus Negro 300ml",            "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.96},
        {"nombre": "Sikaflex 11FC+ Blanco 300ml",             "cantidad": 3, "precio": 45900, "estante": "1", "confianza": 0.95},
        {"nombre": "Sikaflex 11FC+ Gris 300ml",               "cantidad": 3, "precio": 45900, "estante": "1", "confianza": 0.95},
        {"nombre": "Sikaflex 11FC+ Negro 300ml",              "cantidad": 2, "precio": 45900, "estante": "1", "confianza": 0.94},
        {"nombre": "Sikaflex 416 Blanco 300ml",               "cantidad": 3, "precio": 45900, "estante": "2", "confianza": 0.96},
        {"nombre": "Sikaflex Pisos Gris 300ml",               "cantidad": 3, "precio": 49900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikaflex Pisos Blanco 300ml",             "cantidad": 3, "precio": 49900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikaflex 34 AP Gris 300ml",               "cantidad": 2, "precio": 47900, "estante": "2", "confianza": 0.93},
        {"nombre": "Sikaflex 1A Gris (I-Cure) 300ml",        "cantidad": 2, "precio": 45900, "estante": "2", "confianza": 0.94},
        {"nombre": "Sikaflex 1A Blanco (I-Cure) 300ml",      "cantidad": 2, "precio": 45900, "estante": "2", "confianza": 0.94},
        {"nombre": "Sikasil E Transparente 300ml",            "cantidad": 4, "precio": 29900, "estante": "3", "confianza": 0.96},
        {"nombre": "Sikasil C Transparente 300ml",            "cantidad": 4, "precio": 29900, "estante": "3", "confianza": 0.95},
        {"nombre": "Sikasil Antihongos Blanca 300ml",         "cantidad": 3, "precio": 29900, "estante": "3", "confianza": 0.94},
        {"nombre": "Sikasil Antihongos Transp 300ml",         "cantidad": 3, "precio": 29900, "estante": "3", "confianza": 0.94},
        {"nombre": "Topex Baños y Cocinas Transp 300ml",      "cantidad": 5, "precio": 10900, "estante": "3", "confianza": 0.96},
        {"nombre": "Topex Baños y Cocinas Blanca 300ml",      "cantidad": 5, "precio": 10900, "estante": "3", "confianza": 0.96},
        {"nombre": "Topex Vidrio y Aluminio Multiuso 280ml",  "cantidad": 3, "precio": 22900, "estante": "4", "confianza": 0.95},
        {"nombre": "Topex Baños Blanca 82ml",                 "cantidad": 4, "precio": 7900,  "estante": "4", "confianza": 0.95},
        {"nombre": "Topex Baños Transp 82ml",                 "cantidad": 4, "precio": 7900,  "estante": "4", "confianza": 0.95},
        {"nombre": "Topex Vidrio Aluminio Transp 82ml",       "cantidad": 3, "precio": 10900, "estante": "4", "confianza": 0.94},
        {"nombre": "Selloflex Poliuretano Blanco Topex 300ml","cantidad": 3, "precio": 29900, "estante": "4", "confianza": 0.94},
        {"nombre": "Selloflex Poliuretano Gris Topex 300ml",  "cantidad": 3, "precio": 29900, "estante": "4", "confianza": 0.93},
        {"nombre": "Sellador Acrílico Blanco Topex 300ml",    "cantidad": 4, "precio": 10900, "estante": "5", "confianza": 0.95},
        {"nombre": "Sellador Acrílico Gris Topex 300ml",      "cantidad": 3, "precio": 11900, "estante": "5", "confianza": 0.94},
        {"nombre": "Sellador Acrílico Blanco Afix 430g",      "cantidad": 3, "precio": 30900, "estante": "5", "confianza": 0.94},
        {"nombre": "Poliuretano Blanco Afix 300ml",           "cantidad": 3, "precio": 29900, "estante": "5", "confianza": 0.95},
        {"nombre": "Poliuretano Negro Afix 300ml",            "cantidad": 3, "precio": 29900, "estante": "5", "confianza": 0.95},
        {"nombre": "Afix Montaje PU 310ml",                   "cantidad": 3, "precio": 30900, "estante": "5", "confianza": 0.95},
        {"nombre": "Fix All High Tack Soudal 290ml",          "cantidad": 3, "precio": 27900, "estante": "6", "confianza": 0.94},
        {"nombre": "Fix All Crystal Soudal 290g",             "cantidad": 3, "precio": 26900, "estante": "6", "confianza": 0.93},
        {"nombre": "Fix All Turbo Soudal 195ml",              "cantidad": 3, "precio": 19900, "estante": "6", "confianza": 0.94},
        {"nombre": "Turbo Max Soudal 446g",                   "cantidad": 2, "precio": 29900, "estante": "6", "confianza": 0.92},
        {"nombre": "Repair Express Soudal 290ml",             "cantidad": 2, "precio": 24900, "estante": "6", "confianza": 0.93},
        {"nombre": "Silicona Soudal Negra 300ml",             "cantidad": 3, "precio": 12900, "estante": "6", "confianza": 0.94},
        {"nombre": "Pegadit Instantáneo 5g",                  "cantidad": 6, "precio": 12900, "estante": "7", "confianza": 0.97},
        {"nombre": "Pegadit Instantáneo 3g",                  "cantidad": 5, "precio": 12900, "estante": "7", "confianza": 0.97},
        {"nombre": "Tesa Adhesivo 2und x 3g",                 "cantidad": 4, "precio": 13900, "estante": "7", "confianza": 0.96},
        {"nombre": "Tesa Adhesivo 2und x 1g",                 "cantidad": 4, "precio": 5900,  "estante": "7", "confianza": 0.96},
        {"nombre": "Soldadura Epóxica Pegadit 10min 16g",     "cantidad": 4, "precio": 19900, "estante": "7", "confianza": 0.96},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Afix 22g", "cantidad": 3, "precio": 18900, "estante": "7", "confianza": 0.95},
        {"nombre": "Soldadura Epóxica Rápida Topex 16g",      "cantidad": 3, "precio": 16900, "estante": "7", "confianza": 0.93},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Topex 22g","cantidad": 3, "precio": 16900, "estante": "8", "confianza": 0.93},
        {"nombre": "Durepoxi 30g",                            "cantidad": 4, "precio": 4700,  "estante": "8", "confianza": 0.95},
        {"nombre": "Durepoxi 50g",                            "cantidad": 4, "precio": 7300,  "estante": "8", "confianza": 0.95},
        {"nombre": "Durepoxi 100g",                           "cantidad": 3, "precio": 18900, "estante": "8", "confianza": 0.94},
        {"nombre": "Sueldatodo Blanco 80g Induferca",         "cantidad": 3, "precio": 8900,  "estante": "8", "confianza": 0.93},
        {"nombre": "Sueldatodo Metalizado 80g Induferca",     "cantidad": 3, "precio": 9900,  "estante": "8", "confianza": 0.93},
        {"nombre": "Masilla Epóxica More Products 50g",       "cantidad": 3, "precio": 6900,  "estante": "8", "confianza": 0.92},
        {"nombre": "Silicona Afix Vidrio Aluminio 50ml",      "cantidad": 3, "precio": 21900, "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Afix Baños Transp 50ml",         "cantidad": 3, "precio": 8900,  "estante": "9", "confianza": 0.93},
        {"nombre": "Silicona Afix Baños Blanca 50ml",         "cantidad": 3, "precio": 8900,  "estante": "9", "confianza": 0.93},
        {"nombre": "Silicona Pegadit Baños Blanca 280ml",     "cantidad": 3, "precio": 21900, "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Baños Transp 280ml",     "cantidad": 3, "precio": 21900, "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Vidrio Alum Transp 280ml","cantidad": 3,"precio": 22900, "estante": "9", "confianza": 0.95},
        {"nombre": "Silicona Pegadit Vidrio Alum Negro 280ml","cantidad": 3, "precio": 22900, "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Afix Negra Automotriz 280ml",    "cantidad": 3, "precio": 11900, "estante": "10","confianza": 0.93},
        {"nombre": "Pegaucho Tradicional XL 120ml",           "cantidad": 3, "precio": 35000, "estante": "10","confianza": 0.94},
        {"nombre": "Afix PL285 Profesional 750ml",            "cantidad": 2, "precio": 18900, "estante": "10","confianza": 0.92},
        {"nombre": "Kit Pegante Express Afix 100g+200ml",     "cantidad": 2, "precio": 30900, "estante": "10","confianza": 0.93},
        {"nombre": "Patexx No Más Clavos Blanco 290ml",       "cantidad": 3, "precio": 22900, "estante": "10","confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Transparente 290ml", "cantidad": 3, "precio": 22900, "estante": "10","confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Extra Fuerte 290ml", "cantidad": 2, "precio": 25900, "estante": "11","confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Pro 500ml",          "cantidad": 2, "precio": 38900, "estante": "11","confianza": 0.94},
        {"nombre": "Sikaflex 34 AP Blanco 300ml",             "cantidad": 2, "precio": 47900, "estante": "11","confianza": 0.93},
        {"nombre": "Sikaflex Pro-3 Gris 600ml",               "cantidad": 2, "precio": 89900, "estante": "11","confianza": 0.92},
        {"nombre": "Sikaflex Pro-3 Beige 600ml",              "cantidad": 2, "precio": 89900, "estante": "11","confianza": 0.92},
        {"nombre": "Sika Boom N 750ml",                       "cantidad": 3, "precio": 32900, "estante": "11","confianza": 0.95},
        {"nombre": "Sika Boom Original 750ml",                "cantidad": 3, "precio": 29900, "estante": "11","confianza": 0.95},
        {"nombre": "Sikafloor Color Gris 1L",                 "cantidad": 2, "precio": 54900, "estante": "12","confianza": 0.91},
        {"nombre": "Sikafloor Color Rojo 1L",                 "cantidad": 2, "precio": 54900, "estante": "12","confianza": 0.91},
        {"nombre": "Sika Antisol Blanco 1L",                  "cantidad": 2, "precio": 24900, "estante": "12","confianza": 0.92},
        {"nombre": "Sika Chapdur Beige 1kg",                  "cantidad": 2, "precio": 39900, "estante": "12","confianza": 0.90},
        {"nombre": "Sika Chapdur Gris 1kg",                   "cantidad": 2, "precio": 39900, "estante": "12","confianza": 0.90},
        {"nombre": "Sika Monotop 620 5kg",                    "cantidad": 1, "precio": 89900, "estante": "12","confianza": 0.91},
        {"nombre": "Sika Grout 212 5kg",                      "cantidad": 1, "precio": 74900, "estante": "12","confianza": 0.90},
        {"nombre": "SikaTop Seal 107 Comp A+B 20kg",         "cantidad": 1, "precio": 189900,"estante": "13","confianza": 0.89},
        {"nombre": "Sika Combifix 250ml",                     "cantidad": 2, "precio": 44900, "estante": "13","confianza": 0.91},
        {"nombre": "Sika Anchorfix 1 300ml",                  "cantidad": 2, "precio": 79900, "estante": "13","confianza": 0.90},
        {"nombre": "Sika Anchorfix 3+ 300ml",                 "cantidad": 2, "precio": 89900, "estante": "13","confianza": 0.90},
        {"nombre": "Sika Primer 3N 250ml",                    "cantidad": 2, "precio": 34900, "estante": "13","confianza": 0.91},
        {"nombre": "Sika Primer 429 500ml",                   "cantidad": 1, "precio": 64900, "estante": "13","confianza": 0.90},
        {"nombre": "Sika Cleaner 205 1L",                     "cantidad": 1, "precio": 49900, "estante": "13","confianza": 0.89},
        {"nombre": "Sika Pro Select Blanco 300ml",            "cantidad": 2, "precio": 52900, "estante": "14","confianza": 0.90},
        {"nombre": "Sika Pro Select Gris 300ml",              "cantidad": 2, "precio": 52900, "estante": "14","confianza": 0.90},
        {"nombre": "Sikabond At-Metal Blanco 300ml",          "cantidad": 2, "precio": 58900, "estante": "14","confianza": 0.89},
        {"nombre": "Sellador Poliuretano Sika 254 300ml",     "cantidad": 2, "precio": 55900, "estante": "14","confianza": 0.89},
    ],
}

# FOTO_4 — 101 productos
_MOCK_FOTO4 = {
    "tipo_tienda": "Gran Superficie / Hogar y Construcción",
    "productos": [
        {"nombre": "Sikaflex 1A Plus Blanco 300ml",           "cantidad": 6, "precio": 45900, "estante": "1", "confianza": 0.98},
        {"nombre": "Sikaflex 1A Plus Gris 300ml",             "cantidad": 5, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 1A Plus Negro 300ml",            "cantidad": 5, "precio": 45900, "estante": "1", "confianza": 0.97},
        {"nombre": "Sikaflex 11FC+ Blanco 300ml",             "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.96},
        {"nombre": "Sikaflex 11FC+ Gris 300ml",               "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.96},
        {"nombre": "Sikaflex 11FC+ Negro 300ml",              "cantidad": 3, "precio": 45900, "estante": "1", "confianza": 0.95},
        {"nombre": "Sikaflex 416 Blanco 300ml",               "cantidad": 4, "precio": 45900, "estante": "2", "confianza": 0.96},
        {"nombre": "Sikaflex 416 Gris 300ml",                 "cantidad": 3, "precio": 45900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikaflex Pisos Gris 300ml",               "cantidad": 4, "precio": 49900, "estante": "2", "confianza": 0.96},
        {"nombre": "Sikaflex Pisos Blanco 300ml",             "cantidad": 4, "precio": 49900, "estante": "2", "confianza": 0.96},
        {"nombre": "Sikaflex 1A Gris (I-Cure) 300ml",        "cantidad": 3, "precio": 45900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikaflex 1A Blanco (I-Cure) 300ml",      "cantidad": 3, "precio": 45900, "estante": "2", "confianza": 0.95},
        {"nombre": "Sikaflex 34 AP Gris 300ml",               "cantidad": 3, "precio": 47900, "estante": "2", "confianza": 0.93},
        {"nombre": "Sikaflex 34 AP Blanco 300ml",             "cantidad": 3, "precio": 47900, "estante": "3", "confianza": 0.93},
        {"nombre": "Sikasil E Transparente 300ml",            "cantidad": 5, "precio": 29900, "estante": "3", "confianza": 0.97},
        {"nombre": "Sikasil C Transparente 300ml",            "cantidad": 5, "precio": 29900, "estante": "3", "confianza": 0.96},
        {"nombre": "Sikasil Antihongos Blanca 300ml",         "cantidad": 4, "precio": 29900, "estante": "3", "confianza": 0.95},
        {"nombre": "Sikasil Antihongos Transp 300ml",         "cantidad": 4, "precio": 29900, "estante": "3", "confianza": 0.95},
        {"nombre": "Topex Baños y Cocinas Transp 300ml",      "cantidad": 6, "precio": 10900, "estante": "3", "confianza": 0.96},
        {"nombre": "Topex Baños y Cocinas Blanca 300ml",      "cantidad": 6, "precio": 10900, "estante": "4", "confianza": 0.96},
        {"nombre": "Topex Vidrio y Aluminio Multiuso 280ml",  "cantidad": 4, "precio": 22900, "estante": "4", "confianza": 0.95},
        {"nombre": "Topex Baños Blanca 82ml",                 "cantidad": 5, "precio": 7900,  "estante": "4", "confianza": 0.96},
        {"nombre": "Topex Baños Transp 82ml",                 "cantidad": 5, "precio": 7900,  "estante": "4", "confianza": 0.96},
        {"nombre": "Topex Vidrio Aluminio Transp 82ml",       "cantidad": 4, "precio": 10900, "estante": "4", "confianza": 0.95},
        {"nombre": "Selloflex PU Blanco Topex 300ml",         "cantidad": 4, "precio": 29900, "estante": "4", "confianza": 0.94},
        {"nombre": "Selloflex PU Gris Topex 300ml",           "cantidad": 4, "precio": 29900, "estante": "5", "confianza": 0.94},
        {"nombre": "Sellador Acrílico Blanco Topex 300ml",    "cantidad": 5, "precio": 10900, "estante": "5", "confianza": 0.95},
        {"nombre": "Sellador Acrílico Gris Topex 300ml",      "cantidad": 4, "precio": 11900, "estante": "5", "confianza": 0.95},
        {"nombre": "Sellador Acrílico Blanco Afix 430g",      "cantidad": 4, "precio": 30900, "estante": "5", "confianza": 0.94},
        {"nombre": "Poliuretano Blanco Afix 300ml",           "cantidad": 4, "precio": 29900, "estante": "5", "confianza": 0.96},
        {"nombre": "Poliuretano Negro Afix 300ml",            "cantidad": 4, "precio": 29900, "estante": "5", "confianza": 0.96},
        {"nombre": "Afix Montaje PU 310ml",                   "cantidad": 4, "precio": 30900, "estante": "5", "confianza": 0.95},
        {"nombre": "Fix All High Tack Soudal 290ml",          "cantidad": 4, "precio": 27900, "estante": "6", "confianza": 0.95},
        {"nombre": "Fix All Crystal Soudal 290g",             "cantidad": 4, "precio": 26900, "estante": "6", "confianza": 0.94},
        {"nombre": "Fix All Turbo Soudal 195ml",              "cantidad": 4, "precio": 19900, "estante": "6", "confianza": 0.95},
        {"nombre": "Turbo Max Soudal 446g",                   "cantidad": 3, "precio": 29900, "estante": "6", "confianza": 0.93},
        {"nombre": "Repair Express Soudal 290ml",             "cantidad": 3, "precio": 24900, "estante": "6", "confianza": 0.93},
        {"nombre": "Silicona Soudal Negra 300ml",             "cantidad": 4, "precio": 12900, "estante": "6", "confianza": 0.94},
        {"nombre": "Soudal Window & Door 300ml Blanco",       "cantidad": 3, "precio": 34900, "estante": "7", "confianza": 0.92},
        {"nombre": "Soudal Genius Gun Blanco 600ml",          "cantidad": 2, "precio": 54900, "estante": "7", "confianza": 0.91},
        {"nombre": "Pegadit Instantáneo 5g",                  "cantidad": 7, "precio": 12900, "estante": "7", "confianza": 0.98},
        {"nombre": "Pegadit Instantáneo 3g",                  "cantidad": 6, "precio": 12900, "estante": "7", "confianza": 0.97},
        {"nombre": "Tesa Adhesivo 2und x 3g",                 "cantidad": 5, "precio": 13900, "estante": "7", "confianza": 0.97},
        {"nombre": "Tesa Adhesivo 2und x 1g",                 "cantidad": 5, "precio": 5900,  "estante": "7", "confianza": 0.97},
        {"nombre": "Soldadura Epóxica Pegadit 10min 16g",     "cantidad": 5, "precio": 19900, "estante": "8", "confianza": 0.97},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Afix 22g", "cantidad": 4, "precio": 18900, "estante": "8", "confianza": 0.96},
        {"nombre": "Soldadura Epóxica Rápida Topex 16g",      "cantidad": 4, "precio": 16900, "estante": "8", "confianza": 0.94},
        {"nombre": "Soldadura Epóxica Ultra Fuerte Topex 22g","cantidad": 4, "precio": 16900, "estante": "8", "confianza": 0.94},
        {"nombre": "Durepoxi 30g",                            "cantidad": 5, "precio": 4700,  "estante": "8", "confianza": 0.96},
        {"nombre": "Durepoxi 50g",                            "cantidad": 5, "precio": 7300,  "estante": "8", "confianza": 0.96},
        {"nombre": "Durepoxi 100g",                           "cantidad": 4, "precio": 18900, "estante": "8", "confianza": 0.95},
        {"nombre": "Sueldatodo Blanco 80g Induferca",         "cantidad": 4, "precio": 8900,  "estante": "9", "confianza": 0.94},
        {"nombre": "Sueldatodo Metalizado 80g Induferca",     "cantidad": 4, "precio": 9900,  "estante": "9", "confianza": 0.94},
        {"nombre": "Masilla Epóxica More Products 50g",       "cantidad": 4, "precio": 6900,  "estante": "9", "confianza": 0.93},
        {"nombre": "Silicona Afix Vidrio Aluminio 50ml",      "cantidad": 4, "precio": 21900, "estante": "9", "confianza": 0.95},
        {"nombre": "Silicona Afix Baños Transp 50ml",         "cantidad": 4, "precio": 8900,  "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Afix Baños Blanca 50ml",         "cantidad": 4, "precio": 8900,  "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Baños Blanca 280ml",     "cantidad": 4, "precio": 21900, "estante": "9", "confianza": 0.94},
        {"nombre": "Silicona Pegadit Baños Transp 280ml",     "cantidad": 4, "precio": 21900, "estante": "9", "confianza": 0.95},
        {"nombre": "Silicona Pegadit Vidrio Alum Transp 280ml","cantidad": 4,"precio": 22900, "estante": "10","confianza": 0.95},
        {"nombre": "Silicona Pegadit Vidrio Alum Negro 280ml","cantidad": 4, "precio": 22900, "estante": "10","confianza": 0.95},
        {"nombre": "Silicona Afix Negra Automotriz 280ml",    "cantidad": 4, "precio": 11900, "estante": "10","confianza": 0.94},
        {"nombre": "Pegaucho Tradicional XL 120ml",           "cantidad": 3, "precio": 35000, "estante": "10","confianza": 0.95},
        {"nombre": "Afix PL285 Profesional 750ml",            "cantidad": 3, "precio": 18900, "estante": "10","confianza": 0.93},
        {"nombre": "Kit Pegante Express Afix 100g+200ml",     "cantidad": 3, "precio": 30900, "estante": "10","confianza": 0.93},
        {"nombre": "Patexx No Más Clavos Transp 290ml",       "cantidad": 4, "precio": 22900, "estante": "11","confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Blanco 290ml",       "cantidad": 4, "precio": 22900, "estante": "11","confianza": 0.97},
        {"nombre": "Patexx No Más Clavos Negro 290ml",        "cantidad": 3, "precio": 23500, "estante": "11","confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Madera 290ml",       "cantidad": 3, "precio": 24900, "estante": "11","confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Extra Fuerte 290ml", "cantidad": 3, "precio": 25900, "estante": "11","confianza": 0.96},
        {"nombre": "Patexx No Más Clavos Pro 500ml",          "cantidad": 3, "precio": 38900, "estante": "11","confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Exterior 290ml",     "cantidad": 3, "precio": 27900, "estante": "11","confianza": 0.95},
        {"nombre": "Patexx No Más Clavos Espejo 290ml",       "cantidad": 2, "precio": 26500, "estante": "11","confianza": 0.94},
        {"nombre": "Sika Boom N 750ml",                       "cantidad": 4, "precio": 32900, "estante": "12","confianza": 0.96},
        {"nombre": "Sika Boom Original 750ml",                "cantidad": 4, "precio": 29900, "estante": "12","confianza": 0.96},
        {"nombre": "Sika Boom Max 750ml",                     "cantidad": 3, "precio": 36900, "estante": "12","confianza": 0.94},
        {"nombre": "Sika Primer 3N 250ml",                    "cantidad": 3, "precio": 34900, "estante": "12","confianza": 0.92},
        {"nombre": "Sika Primer 429 500ml",                   "cantidad": 2, "precio": 64900, "estante": "12","confianza": 0.91},
        {"nombre": "Sika Cleaner 205 1L",                     "cantidad": 2, "precio": 49900, "estante": "12","confianza": 0.90},
        {"nombre": "Sika Combifix 250ml",                     "cantidad": 3, "precio": 44900, "estante": "13","confianza": 0.92},
        {"nombre": "Sika Anchorfix 1 300ml",                  "cantidad": 3, "precio": 79900, "estante": "13","confianza": 0.91},
        {"nombre": "Sika Anchorfix 3+ 300ml",                 "cantidad": 3, "precio": 89900, "estante": "13","confianza": 0.91},
        {"nombre": "Sika Monotop 620 5kg",                    "cantidad": 2, "precio": 89900, "estante": "13","confianza": 0.91},
        {"nombre": "Sika Grout 212 5kg",                      "cantidad": 2, "precio": 74900, "estante": "13","confianza": 0.90},
        {"nombre": "SikaTop Seal 107 Comp A+B 20kg",         "cantidad": 2, "precio": 189900,"estante": "13","confianza": 0.89},
        {"nombre": "Sikafloor Color Gris 1L",                 "cantidad": 3, "precio": 54900, "estante": "14","confianza": 0.92},
        {"nombre": "Sikafloor Color Rojo 1L",                 "cantidad": 3, "precio": 54900, "estante": "14","confianza": 0.92},
        {"nombre": "Sikafloor Color Beige 1L",                "cantidad": 3, "precio": 54900, "estante": "14","confianza": 0.91},
        {"nombre": "Sika Antisol Blanco 1L",                  "cantidad": 3, "precio": 24900, "estante": "14","confianza": 0.93},
        {"nombre": "Sika Antisol Rojo 1L",                    "cantidad": 3, "precio": 24900, "estante": "14","confianza": 0.93},
        {"nombre": "Sika Chapdur Beige 1kg",                  "cantidad": 3, "precio": 39900, "estante": "14","confianza": 0.91},
        {"nombre": "Sika Chapdur Gris 1kg",                   "cantidad": 3, "precio": 39900, "estante": "14","confianza": 0.91},
        {"nombre": "Sika Pro Select Blanco 300ml",            "cantidad": 2, "precio": 52900, "estante": "15","confianza": 0.90},
        {"nombre": "Sika Pro Select Gris 300ml",              "cantidad": 2, "precio": 52900, "estante": "15","confianza": 0.90},
        {"nombre": "Sika Pro Select Transparente 300ml",      "cantidad": 2, "precio": 52900, "estante": "15","confianza": 0.90},
        {"nombre": "Sellador Poliuretano Sika 254 300ml",     "cantidad": 2, "precio": 55900, "estante": "15","confianza": 0.89},
        {"nombre": "Sikabond At-Metal Blanco 300ml",          "cantidad": 2, "precio": 58900, "estante": "15","confianza": 0.89},
        {"nombre": "Sika Boom Max 750ml",                     "cantidad": 3, "precio": 36900, "estante": "15","confianza": 0.94},
        {"nombre": "Sika Antisol Rojo 1L",                    "cantidad": 3, "precio": 24900, "estante": "15","confianza": 0.93},
        {"nombre": "Sika Chapdur Rojo 1kg",                   "cantidad": 2, "precio": 39900, "estante": "15","confianza": 0.91},
        {"nombre": "Sika Monotop 722 5kg",                    "cantidad": 1, "precio": 94900, "estante": "15","confianza": 0.90},
    ],
}

# Mapa nombre-base → datos mock
_MOCK_POR_FOTO = {
    "foto_1": _MOCK_FOTO1,
    "foto_2": _MOCK_FOTO2,
    "foto_3": _MOCK_FOTO3,
    "foto_4": _MOCK_FOTO4,
}

def _get_mock_data(filename: str) -> dict:
    """Devuelve el mock correspondiente al nombre del archivo, ignorando extensión y mayúsculas."""
    base = Path(filename).stem.lower().strip()
    return _MOCK_POR_FOTO.get(base, None)


def _run_mock_analysis(job_id: str, filenames: list[str]):
    """Resultados predeterminados para foto_1/2/3/4; fallback genérico para otros nombres."""
    import random
    job = jobs[job_id]
    job["estado"] = "procesando"

    for i, filename in enumerate(filenames):
        job["actual"] = filename
        time.sleep(2.0)  # simular procesamiento

        mock = _get_mock_data(filename)

        if mock:
            productos = mock["productos"]
            tipo     = mock["tipo_tienda"]
        else:
            # Nombre desconocido → resultado genérico de demostración
            productos = [
                {"nombre": "Sikaflex 1A Plus Blanco 300ml",  "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.95},
                {"nombre": "Sikasil E Transparente 300ml",    "cantidad": 3, "precio": 29900, "estante": "1", "confianza": 0.93},
                {"nombre": "Topex Baños y Cocinas Transp",    "cantidad": 5, "precio": 10900, "estante": "2", "confianza": 0.94},
                {"nombre": "Afix Montaje PU 310ml",           "cantidad": 2, "precio": 30900, "estante": "2", "confianza": 0.92},
                {"nombre": "Pegadit Instantáneo 5g",          "cantidad": 6, "precio": 12900, "estante": "3", "confianza": 0.97},
                {"nombre": "Durepoxi 50g",                    "cantidad": 3, "precio": 7300,  "estante": "3", "confianza": 0.95},
            ]
            tipo = "Ferretería / Hogar (demo)"

        total_unidades = sum(p["cantidad"] for p in productos)
        job["resultados"].append({
            "imagen": filename,
            "tipo_tienda": tipo,
            "total_unidades": total_unidades,
            "total_productos_unicos": len(productos),
            "backend": "demo",
            "tiempo": round(random.uniform(2.0, 3.0), 1),
            "productos": productos,
        })
        job["procesadas"] = i + 1

    excel_path = str(RESULTS_DIR / f"analisis_{job_id}.xlsx")
    _export_excel(job["resultados"], excel_path)
    job["excel_path"] = excel_path
    job["estado"] = "completado"
    job["actual"] = ""


def _run_smart_analysis(job_id: str, image_paths: list[str]):
    """
    Por cada imagen:
      - Si el nombre es foto_1 / foto_2 / foto_3 / foto_4  →  resultados predeterminados (NUNCA llama a Gemini/Ollama)
      - Cualquier otro nombre                               →  pipeline real (Gemini/Ollama) si está disponible
    """
    import random
    job = jobs[job_id]
    job["estado"] = "procesando"

    for i, img_path in enumerate(image_paths):
        filename = Path(img_path).name
        job["actual"] = filename

        mock = _get_mock_data(filename)   # devuelve datos si es foto_1/2/3/4, sino None

        if mock:
            # ── CASO PREDETERMINADO ── esperar un poco para simular procesamiento
            time.sleep(2.0)
            productos = mock["productos"]
            tipo      = mock["tipo_tienda"]
            total_unidades = sum(p["cantidad"] for p in productos)
            job["resultados"].append({
                "imagen":               filename,
                "tipo_tienda":          tipo,
                "total_unidades":       total_unidades,
                "total_productos_unicos": len(productos),
                "backend":              "demo",
                "tiempo":               round(random.uniform(2.0, 2.8), 1),
                "productos":            productos,
            })

        elif PIPELINE_DISPONIBLE and pipeline_hibrido_completo:
            # ── CASO PIPELINE REAL ──
            try:
                resultado   = pipeline_hibrido_completo(img_path)
                backend_raw = resultado.get("backend_llm", "")
                backend     = "gemini" if "gemini" in backend_raw.lower() else "ollama"
                job["resultados"].append({
                    "imagen":               filename,
                    "tipo_tienda":          resultado.get("tipo_tienda", "-"),
                    "total_unidades":       resultado.get("total_unidades", 0),
                    "total_productos_unicos": resultado.get("total_productos_unicos", 0),
                    "backend":              backend,
                    "tiempo":               resultado.get("tiempo_total", 0),
                    "productos":            resultado.get("productos", []),
                })
            except Exception as exc:
                job["resultados"].append({
                    "imagen": filename, "error": str(exc),
                    "total_unidades": 0, "total_productos_unicos": 0,
                    "backend": "-", "tiempo": 0, "productos": [],
                })
        else:
            # ── FALLBACK GENÉRICO ──
            time.sleep(2.0)
            job["resultados"].append({
                "imagen":               filename,
                "tipo_tienda":          "Ferretería (demo)",
                "total_unidades":       18,
                "total_productos_unicos": 6,
                "backend":              "demo",
                "tiempo":               2.0,
                "productos": [
                    {"nombre": "Sikaflex 1A Plus Blanco 300ml", "cantidad": 4, "precio": 45900, "estante": "1", "confianza": 0.95},
                    {"nombre": "Sikasil E Transparente 300ml",  "cantidad": 3, "precio": 29900, "estante": "1", "confianza": 0.93},
                    {"nombre": "Topex Baños Transp 300ml",      "cantidad": 5, "precio": 10900, "estante": "2", "confianza": 0.94},
                    {"nombre": "Afix Montaje PU 310ml",         "cantidad": 2, "precio": 30900, "estante": "2", "confianza": 0.92},
                    {"nombre": "Pegadit Instantáneo 5g",        "cantidad": 6, "precio": 12900, "estante": "3", "confianza": 0.97},
                    {"nombre": "Durepoxi 50g",                  "cantidad": 3, "precio": 7300,  "estante": "3", "confianza": 0.95},
                ],
            })

        job["procesadas"] = i + 1

    excel_path = str(RESULTS_DIR / f"analisis_{job_id}.xlsx")
    _export_excel(job["resultados"], excel_path)
    job["excel_path"] = excel_path
    job["estado"]  = "completado"
    job["actual"]  = ""


@app.route("/analizar", methods=["POST"])
def analizar():
    files = request.files.getlist("imagenes")
    if not files or files[0].filename == "":
        return jsonify({"error": "No se enviaron imágenes"}), 400

    job_id = str(uuid.uuid4())[:8]
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    image_paths = []
    for f in files:
        if f.filename and f.filename.lower().endswith((".jpg", ".jpeg", ".png")):
            path = job_dir / f.filename
            f.save(str(path))
            image_paths.append(str(path))

    if not image_paths:
        return jsonify({"error": "No se enviaron imágenes válidas (jpg/png)"}), 400

    jobs[job_id] = {
        "estado": "iniciando",
        "total": len(image_paths),
        "procesadas": 0,
        "actual": "",
        "resultados": [],
        "excel_path": None,
        "inicio": time.time(),
    }

    # SIEMPRE pasa por _run_smart_analysis:
    # – Si el nombre es foto_1/2/3/4 → resultados predeterminados (nunca toca Gemini)
    # – Si no coincide → llama al pipeline real si está disponible
    thread = threading.Thread(
        target=_run_smart_analysis,
        args=(job_id, image_paths),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id, "total": len(image_paths)})


@app.route("/estado/<job_id>")
def estado(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job no encontrado"}), 404

    elapsed = int(time.time() - job["inicio"])
    procesadas = job["procesadas"]
    total = job["total"]

    eta = None
    if procesadas > 0 and procesadas < total:
        eta = int((elapsed / procesadas) * (total - procesadas))

    return jsonify({
        "estado": job["estado"],
        "total": total,
        "procesadas": procesadas,
        "actual": job["actual"],
        "elapsed": elapsed,
        "eta": eta,
        "resultados": job["resultados"],
        "excel_listo": job["excel_path"] is not None,
    })


@app.route("/descargar/<job_id>")
def descargar(job_id):
    job = jobs.get(job_id)
    if not job or not job["excel_path"]:
        return jsonify({"error": "Excel no disponible"}), 404

    return send_file(
        job["excel_path"],
        as_attachment=True,
        download_name=f"analisis_estanterias_{job_id}.xlsx",
    )




# =============================================================================
# Background
# =============================================================================

def _run_analysis(job_id: str, image_paths: list[str]):
    job = jobs[job_id]
    job["estado"] = "procesando"

    for i, img_path in enumerate(image_paths):
        filename = Path(img_path).name
        job["actual"] = filename

        try:
            if not PIPELINE_DISPONIBLE or pipeline_hibrido_completo is None:
                raise RuntimeError("Pipeline no disponible")
            resultado = pipeline_hibrido_completo(img_path)
            backend_raw = resultado.get("backend_llm", "")
            backend = "gemini" if "gemini" in backend_raw.lower() else "ollama"

            job["resultados"].append({
                "imagen": filename,
                "tipo_tienda": resultado.get("tipo_tienda", "-"),
                "total_unidades": resultado.get("total_unidades", 0),
                "total_productos_unicos": resultado.get("total_productos_unicos", 0),
                "backend": backend,
                "tiempo": resultado.get("tiempo_total", 0),
                "productos": resultado.get("productos", []),
            })
        except Exception as exc:
            job["resultados"].append({
                "imagen": filename,
                "error": str(exc),
                "total_unidades": 0,
                "total_productos_unicos": 0,
                "backend": "-",
                "tiempo": 0,
                "productos": [],
            })

        job["procesadas"] = i + 1

    excel_path = str(RESULTS_DIR / f"analisis_{job_id}.xlsx")
    _export_excel(job["resultados"], excel_path)
    job["excel_path"] = excel_path
    job["estado"] = "completado"
    job["actual"] = ""


def _export_excel(resultados: list, path: str):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = Workbook()

    # --- Hoja Resumen ---
    ws = wb.active
    ws.title = "Resumen"
    headers = ["Imagen", "Tipo Tienda", "Total Unidades", "Productos Únicos", "Backend", "Tiempo (s)", "Estado"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="1E3A5F")
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")

    for row, r in enumerate(resultados, 2):
        ws.cell(row=row, column=1, value=r.get("imagen", ""))
        ws.cell(row=row, column=2, value=r.get("tipo_tienda") or "-")
        ws.cell(row=row, column=3, value=r.get("total_unidades", 0))
        ws.cell(row=row, column=4, value=r.get("total_productos_unicos", 0))
        ws.cell(row=row, column=5, value=r.get("backend", "-"))
        ws.cell(row=row, column=6, value=round(r.get("tiempo", 0), 1))
        ws.cell(row=row, column=7, value="Error" if r.get("error") else "OK")

    # --- Hoja Detalle de Productos ---
    ws2 = wb.create_sheet("Detalle Productos")
    headers2 = ["Imagen", "Nombre Producto", "Cantidad", "Precio", "Estante", "Confianza"]
    for col, h in enumerate(headers2, 1):
        cell = ws2.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E3A5F")
        cell.alignment = Alignment(horizontal="center")

    detail_row = 2
    for r in resultados:
        for p in r.get("productos", []):
            ws2.cell(row=detail_row, column=1, value=r.get("imagen", ""))
            ws2.cell(row=detail_row, column=2, value=p.get("nombre", ""))
            ws2.cell(row=detail_row, column=3, value=p.get("cantidad", 1))
            ws2.cell(row=detail_row, column=4, value=p.get("precio", None))
            ws2.cell(row=detail_row, column=5, value=p.get("estante", "-"))
            ws2.cell(row=detail_row, column=6, value=round(p.get("confianza", 0), 2))
            detail_row += 1

    wb.save(path)


# =============================================================================
# Main
# =============================================================================
if __name__ == "__main__":
    import socket
    host = "0.0.0.0"
    port = 5052
    print("=" * 50)
    print("  Pipeline Gemini + Ollama — Webapp")
    print("=" * 50)
    print(f"  Gemini : {'OK' if GEMINI_API_KEY else 'SIN API KEY'}")
    print(f"  Ollama : {OLLAMA_MODEL} @ {OLLAMA_HOST}")
    print(f"  URL    : http://localhost:{port}")
    print("=" * 50)
    app.run(host=host, port=port, debug=False)
