import re

filepath = r"c:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\Proyecto-Alejandra-Benedetti\app\templates\index.html"

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the new simulator section start
sim_start = content.find('<!-- SIMULADOR AVANZADO')
# Find the correct INFORME DE COSTOS section (second occurrence)
costos_marker = '<!-- INFORME DE COSTOS -->'
first_costos = content.find(costos_marker, sim_start)
# Find the <section id="sec-costos" after the first INFORME DE COSTOS marker
second_costos_section = content.find('<section id="sec-costos"', first_costos)
# Find the </section> of the correct costos section
end_costos = content.find('</section>', second_costos_section) + len('</section>')

# Find the next section after costos
guia_marker = '<!-- GUÍA DE APLICACIÓN -->'
guia_pos = content.find(guia_marker, end_costos)

# Build clean content
before_sim = content[:sim_start]
sim_section = content[sim_start:guia_pos]

# Remove duplicate sec-costos sections within sim_section
# Find the last occurrence of <!-- INFORME DE COSTOS --> and its section
last_costos_start = sim_section.rfind('<!-- INFORME DE COSTOS -->')
clean_sim = sim_section[:last_costos_start]

# Add the correct costos and guia sections
after_costos = content[end_costos:]
clean_sim += """        <!-- INFORME DE COSTOS -->
""" + content[second_costos_section:guia_pos]

# Write back
with open(filepath, 'w', encoding='utf-8') as f:
    f.write(before_sim + clean_sim + content[guia_pos:])

print("Cleaned up duplicate sections")
print(f"Simulator section starts at character: {sim_start}")
print(f"Guide section starts at character: {guia_pos}")
