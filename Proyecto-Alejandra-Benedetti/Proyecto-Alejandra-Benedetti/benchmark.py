"""
benchmark.py — Evalúa el pipeline Gemini+Ollama contra el dataset taxing.

Uso:
  python benchmark.py [--n 20] [--start 0] [--output resultados_benchmark.json]

El ground truth cuenta el número de bounding-boxes por imagen en annotations.csv.
El pipeline devuelve total_unidades. Comparamos ambas métricas.
"""

import os
import sys
import csv
import json
import time
import argparse
from pathlib import Path
from collections import defaultdict

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
ARCHIVE  = BASE_DIR / "archive"
IMAGES   = ARCHIVE / "images"
ANN_CSV  = ARCHIVE / "annotations.csv"

# ── Cargar ground truth ────────────────────────────────────────────────────────
def load_ground_truth():
    gt = defaultdict(int)
    with open(ANN_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            gt[row["img_name"]] += 1
    return dict(gt)


# ── Pipeline ───────────────────────────────────────────────────────────────────
sys.path.insert(0, str(BASE_DIR / "app"))
from pipeline_hibrido import pipeline_hibrido_completo


# ── Métricas ───────────────────────────────────────────────────────────────────
def mae(preds, gts):
    return sum(abs(p - g) for p, g in zip(preds, gts)) / len(preds)

def rmse(preds, gts):
    import math
    return math.sqrt(sum((p - g) ** 2 for p, g in zip(preds, gts)) / len(preds))

def mape(preds, gts):
    errs = [abs(p - g) / g for p, g in zip(preds, gts) if g > 0]
    return 100 * sum(errs) / len(errs) if errs else float("nan")

def within_n(preds, gts, n):
    ok = sum(1 for p, g in zip(preds, gts) if abs(p - g) <= n)
    return 100 * ok / len(preds)


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Benchmark pipeline vs ground truth")
    parser.add_argument("--n",      type=int, default=20,  help="Número de imágenes a evaluar")
    parser.add_argument("--start",  type=int, default=0,   help="Imagen inicial (índice)")
    parser.add_argument("--output", default="resultados_benchmark.json")
    parser.add_argument("--all",    action="store_true",   help="Evaluar todas las imágenes")
    parser.add_argument("--delay",       type=float, default=2.0, help="Segundos entre requests (default 2)")
    parser.add_argument("--model",       default=None, help="Override GEMINI_MODEL (ej: gemini-2.0-flash)")
    parser.add_argument("--solo-ollama", action="store_true", help="Usar solo Ollama, saltar Gemini")
    args = parser.parse_args()

    # Override model si se especifica
    if args.model:
        import app.pipeline_hibrido as ph
        ph.GEMINI_MODEL = args.model
        print(f"[benchmark] Usando modelo Gemini: {args.model}")

    gt = load_ground_truth()
    images = sorted(gt.keys())

    if args.all:
        subset = images
    else:
        subset = images[args.start : args.start + args.n]

    print(f"\n{'='*60}")
    print(f"  BENCHMARK — {len(subset)} imágenes")
    print(f"{'='*60}\n")

    resultados = []
    pred_counts = []
    gt_counts   = []
    errores     = 0
    t_total     = time.time()

    for i, img_name in enumerate(subset):
        img_path = str(IMAGES / img_name)
        gt_count = gt[img_name]

        print(f"[{i+1:3d}/{len(subset)}] {img_name}  GT={gt_count:3d} ", end="", flush=True)

        try:
            if args.solo_ollama:
                from pipeline_hibrido import fase_ollama
                res = fase_ollama(img_path)
                if res.get("error"):
                    raise RuntimeError(res["error"])
                res["tiempo_total"] = res.get("tiempo", 0)
            else:
                res = pipeline_hibrido_completo(img_path)
                if res.get("error"):
                    raise RuntimeError(res["error"])

            pred_unidades  = res.get("total_unidades", 0)
            pred_unicos    = res.get("total_productos_unicos", 0)
            # GT = bounding boxes (product placements) → comparar con productos únicos
            pred = pred_unicos
            backend = res.get("backend", "?")
            tiempo  = res.get("tiempo_total", 0)
            error_abs = abs(pred - gt_count)
            pct_err   = 100 * error_abs / gt_count if gt_count else float("nan")

            print(f"unicos={pred_unicos:3d} uds={pred_unidades:3d}  err={error_abs:3d} ({pct_err:5.1f}%)  [{backend}]  {tiempo:.1f}s")

            resultados.append({
                "imagen":             img_name,
                "gt":                 gt_count,
                "pred":               pred,
                "pred_unidades":      pred_unidades,
                "pred_unicos":        pred_unicos,
                "error_abs":          error_abs,
                "pct_error":          round(pct_err, 2),
                "backend":            backend,
                "tiempo":             tiempo,
                "productos":          res.get("productos", []),
            })
            pred_counts.append(pred)
            gt_counts.append(gt_count)

        except Exception as e:
            err_str = str(e)
            print(f"ERROR: {err_str[:120]}")
            errores += 1
            resultados.append({
                "imagen": img_name,
                "gt":     gt_count,
                "error":  err_str,
            })

        # Delay entre requests para no exceder rate limit
        if i < len(subset) - 1:
            time.sleep(args.delay)

    elapsed = round(time.time() - t_total, 1)
    n_ok = len(pred_counts)

    if n_ok:
        print(f"\n{'='*60}")
        print(f"  RESULTADOS ({n_ok}/{len(subset)} imágenes procesadas, {errores} errores)")
        print(f"{'='*60}")
        print(f"  MAE         : {mae(pred_counts, gt_counts):.2f} unidades")
        print(f"  RMSE        : {rmse(pred_counts, gt_counts):.2f}")
        print(f"  MAPE        : {mape(pred_counts, gt_counts):.1f}%")
        print(f"  ±3 unidades : {within_n(pred_counts, gt_counts, 3):.1f}%")
        print(f"  ±5 unidades : {within_n(pred_counts, gt_counts, 5):.1f}%")
        print(f"  ±10 unidades: {within_n(pred_counts, gt_counts, 10):.1f}%")
        print(f"  Tiempo total: {elapsed}s  ({elapsed/n_ok:.1f}s/imagen)")
        print(f"{'='*60}\n")

        summary = {
            "n_imagenes": len(subset),
            "n_procesadas": n_ok,
            "n_errores": errores,
            "mae":   round(mae(pred_counts,  gt_counts), 3),
            "rmse":  round(rmse(pred_counts, gt_counts), 3),
            "mape":  round(mape(pred_counts, gt_counts), 2),
            "within_3": round(within_n(pred_counts, gt_counts,  3), 2),
            "within_5": round(within_n(pred_counts, gt_counts,  5), 2),
            "within_10":round(within_n(pred_counts, gt_counts, 10), 2),
            "tiempo_total_s": elapsed,
            "tiempo_por_imagen_s": round(elapsed / n_ok, 2),
        }
    else:
        summary = {"error": "Ninguna imagen procesada correctamente"}

    output = {
        "summary":    summary,
        "resultados": resultados,
    }
    out_path = BASE_DIR / args.output
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Resultados guardados en: {out_path}")


if __name__ == "__main__":
    main()
