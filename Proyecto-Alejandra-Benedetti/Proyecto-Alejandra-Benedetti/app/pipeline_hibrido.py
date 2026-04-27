"""
Pipeline: Gemini Vision (primario) + Ollama VLM (fallback)

Analiza imágenes de estanterías directamente con modelos de visión.
Gemini identifica productos, marcas, cantidades y precios.
Si Gemini falla, intenta con Ollama (qwen2.5vl:7b local).
"""

import os
import sys
import json
import time
import io
import re
import base64
import traceback
from typing import Callable, Optional
from PIL import Image

# ─────────────────────────────────────────────────────────────
# Cargar .env
# ─────────────────────────────────────────────────────────────

def _load_env_file():
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if not os.path.exists(env_path):
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
        return
    except ImportError:
        pass
    with open(env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, val = line.partition('=')
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val

_load_env_file()

# ─────────────────────────────────────────────────────────────
# Configuración
# ─────────────────────────────────────────────────────────────

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
GEMINI_MODEL   = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')

OLLAMA_HOST  = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'qwen2.5vl:7b')

MAX_CANT_PER_PRODUCT = 30

# ─────────────────────────────────────────────────────────────
# Prompt de alta precisión
# ─────────────────────────────────────────────────────────────

_PROMPT = """Eres un auditor experto en inventario de retail. Analiza esta imagen de estantería con máxima precisión.

PASO 1 — CONTEO GLOBAL (antes de identificar):
Antes de nombrar productos, cuenta VISUALMENTE el total de SKUs distintos visibles en toda la estantería. Un SKU = una posición única en el estante (aunque sea el mismo producto repetido en otra ubicación, es otro SKU).

PASO 2 — RECORRIDO FILA POR FILA:
Recorre de arriba hacia abajo. En cada fila, de izquierda a derecha, anota CADA posición de producto:
- Si hay 5 botellas de Vodka A seguidas → 1 entrada con c=5
- Si hay 3 botellas de Vodka A en fila sup y 4 en fila inf → 2 entradas separadas
- Si hay 40 botellas distintas visibles → lista ~40 entradas

PASO 3 — NOMBRES:
Incluye: marca + nombre + tamaño/presentación. Si no es legible: describe el envase físico.
- Correcto: "Patrón Silver Tequila 750ml"
- Correcto: "Stuyvesant Original 20 cigarrillos"
- Incorrecto: "botella de licor" (demasiado genérico)

REGLAS CRÍTICAS:
- NO agrupes botellas distintas en una sola entrada genérica como "surtido de licores".
- Cada producto con etiqueta diferente = entrada separada en la lista.
- "c" = unidades físicas visibles de ESE producto en ESA fila. No cuentes stock detrás.
- Una caja display ("Contiene 24 ud") = c:1, no c:24.
- Precios: léelos de la etiqueta del estante. Si no es legible usa 0.
- Posición: "sup"=filas altas, "med"=filas medias, "inf"=filas bajas.

FORMATO DE SALIDA — responde ÚNICAMENTE con este JSON, sin texto adicional:
{"p":[{"n":"MARCA Producto Presentación","c":N,"e":"sup|med|inf","pr":0.0}],"tu":N,"t":"licoreria|supermercado|farmacia|ferreteria|otros"}

VALIDACIÓN antes de responder:
- ¿El número de entradas en "p" se aproxima al total de SKUs que conté en el Paso 1? ✓
- ¿La suma de todos los "c" coincide con "tu"? ✓
- ¿Listé cada producto con etiqueta diferente por separado? ✓"""

# Prompt simplificado para modelos locales pequeños (llava-phi3, moondream)
_PROMPT_SIMPLE = """Look at this retail shelf photo. Tell me exactly what products you see.

For each DIFFERENT product on the shelves, tell me:
1. What it is (brand and product name if you can read it)
2. How many packages/boxes/bottles of it are visible
3. Where it is: top shelf, middle shelf, or bottom shelf

Respond ONLY with valid JSON in this exact format:
{"p":[{"n":"actual product name","c":2,"e":"sup","pr":0.0},{"n":"another product","c":5,"e":"med","pr":1.99}],"tu":7,"t":"retail"}

Important: "tu" must equal the sum of all "c" values. Only list products you can actually see."""


# ─────────────────────────────────────────────────────────────
# Fase Gemini
# ─────────────────────────────────────────────────────────────

def fase_gemini(image_path: str) -> dict:
    """Analiza la imagen con Google Gemini Vision."""
    if not GEMINI_API_KEY:
        return {'error': 'GEMINI_API_KEY no configurada'}

    try:
        from google import genai
        from google.genai import types as genai_types

        client = genai.Client(api_key=GEMINI_API_KEY)

        img = Image.open(image_path).convert('RGB')
        if max(img.size) > 2048:
            ratio = 2048 / max(img.size)
            img = img.resize((int(img.size[0] * ratio), int(img.size[1] * ratio)), Image.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=85)
        img_bytes = buf.getvalue()

        t0 = time.time()
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                genai_types.Content(
                    role='user',
                    parts=[
                        genai_types.Part(text=_PROMPT),
                        genai_types.Part(
                            inline_data=genai_types.Blob(
                                mime_type='image/jpeg',
                                data=img_bytes,
                            )
                        ),
                    ],
                )
            ],
            config=genai_types.GenerateContentConfig(
                system_instruction='Eres un auditor experto en inventario visual de ferretería y retail. Tu prioridad es precisión: lees etiquetas con cuidado y cuentas unidades visibles sin adivinar.',
                temperature=0.0,
                max_output_tokens=16000,
            ),
        )
        elapsed = round(time.time() - t0, 2)

        productos, tipo_tienda = _parse_respuesta(response.text)
        total = sum(p.get('cantidad', 0) for p in productos)

        print(f'[Gemini] {len(productos)} productos | {total} unidades | {elapsed}s')
        return {
            'productos': productos,
            'tipo_tienda': tipo_tienda,
            'total_unidades': total,
            'total_productos_unicos': len(productos),
            'tiempo': elapsed,
            'backend': 'gemini',
        }

    except Exception as e:
        traceback.print_exc()
        return {'error': str(e)}


# ─────────────────────────────────────────────────────────────
# Fase Ollama (fallback)
# ─────────────────────────────────────────────────────────────

def _image_to_base64(image_path: str, max_size: int = 1024) -> str:
    img = Image.open(image_path).convert('RGB')
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        img = img.resize((int(img.size[0] * ratio), int(img.size[1] * ratio)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=85)
    return base64.b64encode(buf.getvalue()).decode('utf-8')


def fase_ollama(image_path: str) -> dict:
    """Analiza la imagen con Ollama (qwen2.5vl:7b) como fallback."""
    import urllib.request

    try:
        img_b64 = _image_to_base64(image_path)

        # Usar prompt simplificado para modelos locales pequeños
        prompt = _PROMPT_SIMPLE if 'llava' in OLLAMA_MODEL or 'moondream' in OLLAMA_MODEL else _PROMPT

        payload = json.dumps({
            'model': OLLAMA_MODEL,
            'prompt': prompt,
            'images': [img_b64],
            'stream': False,
            'options': {'temperature': 0.1},
        }).encode('utf-8')

        url = f'{OLLAMA_HOST.rstrip("/")}/api/generate'
        req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'})

        t0 = time.time()
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        elapsed = round(time.time() - t0, 2)

        texto = data.get('response', '')
        productos, tipo_tienda = _parse_respuesta(texto)
        total = sum(p.get('cantidad', 0) for p in productos)

        print(f'[Ollama] {len(productos)} productos | {total} unidades | {elapsed}s')
        return {
            'productos': productos,
            'tipo_tienda': tipo_tienda,
            'total_unidades': total,
            'total_productos_unicos': len(productos),
            'tiempo': elapsed,
            'backend': 'ollama',
        }

    except Exception as e:
        traceback.print_exc()
        return {'error': str(e)}


# ─────────────────────────────────────────────────────────────
# Parseo de respuesta
# ─────────────────────────────────────────────────────────────

def _parse_respuesta(texto: str) -> tuple[list, str]:
    """Devuelve (lista_productos, tipo_tienda)."""
    texto = texto.strip()

    md = re.search(r'```(?:json)?\s*([\s\S]*?)```', texto)
    if md:
        texto = md.group(1).strip()

    jm = re.search(r'\{[\s\S]*\}', texto)
    if jm:
        fragment = jm.group()
        data = None
        try:
            data = json.loads(fragment)
        except json.JSONDecodeError:
            for closing in [']}', '"]}', '"}]}', '0}]}']:
                try:
                    data = json.loads(fragment + closing)
                    break
                except Exception:
                    pass

        if data:
            prods = data.get('p') or data.get('productos') or data.get('products') or []
            tipo = str(data.get('t') or data.get('tipo') or 'ferreteria')
            if isinstance(prods, list):
                return _normalizar(prods), tipo

    # Fallback regex
    productos = []
    pattern = r'"n"\s*:\s*"([^"]*?)"\s*,\s*"c"\s*:\s*(\d+)\s*,\s*"e"\s*:\s*"([^"]*?)"\s*,\s*"pr"\s*:\s*([\d.]+)'
    for m in re.finditer(pattern, texto):
        productos.append({
            'nombre': m.group(1),
            'cantidad': min(int(m.group(2)), MAX_CANT_PER_PRODUCT),
            'estante': m.group(3),
            'precio': float(m.group(4)),
        })
    if productos:
        return _deduplicar(productos), 'ferreteria'

    return [], 'desconocido'


def _normalizar(productos: list) -> list:
    out = []
    for p in productos:
        if not isinstance(p, dict):
            continue
        nombre = (p.get('n') or p.get('nombre') or p.get('name') or 'Producto')
        try:
            cantidad = int(float(p.get('c') or p.get('cantidad') or 1))
        except (TypeError, ValueError):
            cantidad = 1
        try:
            precio = float(p.get('pr') or p.get('precio') or 0.0)
        except (TypeError, ValueError):
            precio = 0.0
        estante_raw = str(p.get('e') or p.get('estante') or 'med').lower()
        estante = {'top': 'sup', 'bottom': 'inf', 'middle': 'med',
                   'upper': 'sup', 'lower': 'inf'}.get(estante_raw, estante_raw)

        out.append({
            'nombre': str(nombre),
            'cantidad': max(1, min(cantidad, MAX_CANT_PER_PRODUCT)),
            'precio': precio,
            'estante': estante,
        })

    return _deduplicar(out[:150])


def _deduplicar(productos: list) -> list:
    merged = {}
    for p in productos:
        key = _normalize_name(p.get('nombre', ''))
        if not key:
            continue
        if key in merged:
            merged[key]['cantidad'] += p.get('cantidad', 0)
            if p.get('precio', 0) > merged[key].get('precio', 0):
                merged[key]['precio'] = p['precio']
        else:
            merged[key] = dict(p)

    for v in merged.values():
        if v.get('cantidad', 0) > MAX_CANT_PER_PRODUCT:
            v['cantidad'] = MAX_CANT_PER_PRODUCT

    return list(merged.values())


def _normalize_name(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r'\s+', ' ', name)
    name = re.sub(r'\b\d+\s*(ml|l|cl|oz|g|kg|mg)\b', '', name).strip()
    name = re.sub(r'[,.\-]+$', '', name).strip()
    return name


# ─────────────────────────────────────────────────────────────
# Pipeline principal
# ─────────────────────────────────────────────────────────────

def pipeline_hibrido_completo(image_path: str, fase_callback: Optional[Callable] = None) -> dict:
    """
    Analiza una imagen de estantería.
    Primario: Gemini Vision. Fallback: Ollama qwen2.5vl:7b.
    """
    t0 = time.time()

    # Primario: Gemini
    if fase_callback:
        fase_callback('fase_gemini')

    resultado = fase_gemini(image_path)

    # Fallback: Ollama
    if resultado.get('error'):
        print(f'[Pipeline] Gemini falló ({resultado["error"]}), intentando Ollama...')
        if fase_callback:
            fase_callback('fase_ollama')
        resultado = fase_ollama(image_path)

    if resultado.get('error'):
        return {
            'error': resultado['error'],
            'tiempo_total': round(time.time() - t0, 2),
        }

    backend_usado = resultado.get('backend', 'gemini')

    return {
        'estrategia': backend_usado,
        'backend': backend_usado,
        'backend_llm': f'{backend_usado}/{GEMINI_MODEL if backend_usado == "gemini" else OLLAMA_MODEL}',
        'tipo_tienda': resultado.get('tipo_tienda', 'ferreteria'),
        'total_unidades': resultado.get('total_unidades', 0),
        'total_productos_unicos': resultado.get('total_productos_unicos', 0),
        'productos': resultado.get('productos', []),
        'tiempo_total': round(time.time() - t0, 2),
    }


# ─────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Pipeline Gemini Vision + Ollama')
    parser.add_argument('imagen', help='Ruta a la imagen')
    parser.add_argument('--output', '-o', help='Ruta de salida JSON')
    parser.add_argument('--ollama', action='store_true', help='Forzar uso de Ollama')
    args = parser.parse_args()

    print('=' * 60)
    print('PIPELINE — Gemini Vision + Ollama')
    print('=' * 60)
    print(f'  Imagen  : {args.imagen}')
    print(f'  Gemini  : {GEMINI_MODEL}')
    print(f'  Ollama  : {OLLAMA_MODEL} @ {OLLAMA_HOST}')
    print('=' * 60)

    if args.ollama:
        resultado = fase_ollama(args.imagen)
        resultado['tiempo_total'] = resultado.get('tiempo', 0)
    else:
        resultado = pipeline_hibrido_completo(args.imagen)

    print(f"\nResultado:")
    print(f"  Backend    : {resultado.get('backend', resultado.get('estrategia', 'N/A'))}")
    print(f"  Productos  : {resultado.get('total_productos_unicos', 0)}")
    print(f"  Unidades   : {resultado.get('total_unidades', 0)}")
    print(f"  Tiempo     : {resultado.get('tiempo_total', resultado.get('tiempo', 0))}s")

    if resultado.get('productos'):
        print(f"\nProductos detectados:")
        for p in resultado['productos']:
            precio_str = f"${p['precio']:.2f}" if p.get('precio', 0) > 0 else 'sin precio'
            print(f"  {p['nombre']} x{p['cantidad']} [{p.get('estante', '?')}] {precio_str}")

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(resultado, f, indent=2, ensure_ascii=False)
        print(f"\nGuardado en: {args.output}")
