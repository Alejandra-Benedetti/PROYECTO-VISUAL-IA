from docx import Document
import json
import os

files_dir = r"C:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\files"
docs = [f for f in os.listdir(files_dir) if f.endswith('.docx')]

for doc_name in docs:
    doc_path = os.path.join(files_dir, doc_name)
    doc = Document(doc_path)
    
    print(f"\n{'='*80}")
    print(f"DOCUMENTO: {doc_name}")
    print(f"{'='*80}")
    
    # Extraer todos los párrafos con su estilo
    for i, para in enumerate(doc.paragraphs):
        if para.text.strip():
            style = para.style.name if para.style else 'Normal'
            print(f"[{style}] {para.text}")
    
    # Extraer tablas si existen
    if doc.tables:
        print(f"\n--- TABLAS ({len(doc.tables)}) ---")
        for t_idx, table in enumerate(doc.tables):
            print(f"\nTabla {t_idx+1}:")
            for row in table.rows:
                cells = [cell.text for cell in row.cells]
                print(f"  {' | '.join(cells)}")
    
    print(f"\n{'='*80}\n")
