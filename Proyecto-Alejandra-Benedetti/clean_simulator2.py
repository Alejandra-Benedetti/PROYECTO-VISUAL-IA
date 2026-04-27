filepath = r"c:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\Proyecto-Alejandra-Benedetti\app\templates\index.html"

with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find lines with sec-costos
costos_lines = [i for i, line in enumerate(lines) if 'sec-costos' in line]
print(f"Found sec-costos at lines: {[l+1 for l in costos_lines]}")

# Find line with GUÍA DE APLICACIÓN
guia_line = None
for i, line in enumerate(lines):
    if 'GUÍA DE APLICACIÓN' in line:
        guia_line = i
        break

print(f"GUÍA DE APLICACIÓN at line: {guia_line+1}")

# Find the LAST </section> before GUÍA DE APLICACIÓN  
last_section_end = None
for i in range(guia_line-1, -1, -1):
    if '</section>' in lines[i]:
        last_section_end = i
        break

print(f"Last </section> before GUÍA at line: {last_section_end+1}")

# Keep lines before first SIMULADOR AVANZADO and from last sec-costos to GUÍA
sim_start = None
for i, line in enumerate(lines):
    if 'SIMULADOR AVANZADO' in line:
        sim_start = i - 1  # Include the comment line before
        break

print(f"SIMULADOR AVANZADO at line: {sim_start+1}")

# Find the correct INFORME DE COSTOS (the one with proper indentation and content)
correct_costos = None
for i in range(guia_line-1, sim_start, -1):
    if '<!-- INFORME DE COSTOS -->' in lines[i] and lines[i].startswith('        '):
        correct_costos = i
        break

print(f"Correct INFORME DE COSTOS at line: {correct_costos+1}")

# Build clean file
clean_lines = lines[:sim_start]  # Everything before simulator
# Add new simulator section (from sim_start to just before first broken INFORME DE COSTOS)
# Find first broken INFORME after new simulator
first_broken_costos = None
for i in range(sim_start, guia_line):
    if '<!-- INFORME DE COSTOS -->' in lines[i] and i > sim_start + 10:
        first_broken_costos = i
        break

print(f"First broken INFORME DE COSTOS at line: {first_broken_costos+1}")

# Add correct costos and guia
clean_lines += lines[correct_costos:guia_line]  # Correct costos section
clean_lines += lines[guia_line:]  # Guía and everything after

with open(filepath, 'w', encoding='utf-8') as f:
    f.writelines(clean_lines)

print(f"\nCleaned! Original: {len(lines)} lines, New: {len(clean_lines)} lines")
