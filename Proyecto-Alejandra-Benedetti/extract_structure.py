import json
from docx import Document
import os

files_dir = r"C:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\files"

# Estructura basada en los documentos
brand_data = {
    "loctite": {
        "name": "LOCTITE",
        "desc": "Adhesivos de Cianoacrilato y Epóxicos",
        "color": "red",
        "icon": "fa-bolt",
        "categories": []
    },
    "pattex": {
        "name": "PATTEX",
        "desc": "Adhesivos de Montaje y Construcción",
        "color": "blue",
        "icon": "fa-hammer",
        "categories": []
    },
    "sista": {
        "name": "SISTA",
        "desc": "Selladores y Siliconas",
        "color": "green",
        "icon": "fa-droplet",
        "categories": []
    },
    "tangit": {
        "name": "TANGIT",
        "desc": "Adhesivos para PVC y Conduit",
        "color": "purple",
        "icon": "fa-tape",
        "categories": []
    }
}

# Extraer productos de Loctite (basado en el documento extraído)
loctite_products = {
    "Epóxicos": {
        "icon": "fa-flask",
        "products": [
            {
                "name": "Epoxi Líquido",
                "subtitle": "Adhesivo estructural bicomponente",
                "desc": "Cliente que necesita pegar madera con metal en una reparación del hogar. Reparación de objetos de plástico duro, piedra o fibra. Uniones que deben quedar visualmente limpias y transparentes.",
                "app": "Proyectos que necesitan resistir agua después del secado. Uso profesional donde se requiere resistencia hasta 70°C.",
                "benefit": "Pega diferente, pega invisible, pega para siempre. Transparente después del curado, sin disolventes, a prueba de agua, resiste hasta 70°C.",
                "cure": "10-15 min secado, 5-7 min tiempo de trabajo",
                "restriction": "No adhiere en polietileno, polipropileno, silicona o PTFE."
            },
            {
                "name": "Epoxi Masilla Blanco/Gris",
                "subtitle": "Masilla epóxica moldeable",
                "desc": "Sellar grietas o esquinas rotas en fregaderos y escaleras. Reparar piezas cerámicas, lavaplatos o azulejos. Reconstrucción de partes rotas.",
                "app": "Reparaciones que luego se van a pintar o lijar. Sellado de tuberías de hierro o canales de agua.",
                "benefit": "La única masilla que te da tiempo, te da acabado, y te da seguridad. Endurece incluso bajo el agua. Se puede lijar, taladrar y pintar.",
                "cure": "90-120 min secado inicial, 40-50 min tiempo de trabajo, 8-12h máxima resistencia",
                "restriction": ""
            },
            {
                "name": "Epoxi Bonder Rollo",
                "subtitle": "Masilla epóxica de endurecimiento rápido",
                "desc": "Fuga de agua urgente en tubería sin poder cerrar el paso. Reparación en campo sin electricidad ni herramientas. Sellado de tanques, cisternas o botes mientras están en uso.",
                "app": "Reparaciones mecánicas en transmisiones, motores o poleas. Cuando el tiempo de reparación no puede exceder 5 minutos.",
                "benefit": "Emergencia resuelta en 5 minutos, sin vaciar el tanque, sin herramientas. Endurece en 5 minutos, funciona bajo el agua.",
                "cure": "5 min endurece, 24h curado total, 50 kg/cm² resistencia",
                "restriction": ""
            },
            {
                "name": "Epoxi-Mil",
                "subtitle": "Soldadura en frío de alta resistencia",
                "desc": "Pegado de metales industriales: acero inoxidable, bronce, aluminio. Reparación de vidrio, porcelana y cerámica de alta exigencia. Relleno de grietas en superficies rugosas.",
                "app": "Proyectos que requieren resistencia a ácidos, aceites y solventes. Uso profesional donde la unión debe ser tan fuerte como el material.",
                "benefit": "Si Super Bonder no alcanza, Epoxi-Mil es la solución definitiva. Resistencia hasta 130 kg/cm², comparable a soldadura.",
                "cure": "45 min para manipular, 80°C temp. máxima",
                "restriction": ""
            },
            {
                "name": "Epoxi Bonder Transparente",
                "subtitle": "Jeringa epóxica de dosificación exacta",
                "desc": "Reparaciones en vidrio, cristal y artículos de acrílico. Pegar porcelana y cerámica donde el acabado debe quedar invisible. Anclajes y chazos para aumentar resistencia de tornillos.",
                "app": "Reparaciones de emergencia que deben quedar listas en 1 hora. PVC rígido, fibra de vidrio y madera con exigencia estética.",
                "benefit": "La reparación más limpia y precisa que puedes ofrecer. Presentación en jeringa, dosificación exacta sin desperdicio. Acabado completamente transparente.",
                "cure": "5 min endurece, 1 hora operable",
                "restriction": ""
            }
        ]
    },
    "Super Bonder": {
        "icon": "fa-tint",
        "products": [
            {
                "name": "Super Bonder Original, Pincel y Precisión",
                "subtitle": "Cianoacrilato multiusos",
                "desc": "Pegado de porcelana, metal, cuero, madera y plástico en segundos. Precisión: zonas de difícil acceso. Pincel: superficies amplias o irregulares sin derrames.",
                "app": "Reparaciones expuestas a agua o lavadora. Triple resistencia: temperatura (-54°C a 120°C), agua (100+ ciclos lavavajillas) y shock.",
                "benefit": "El único pegante con tres aplicadores y triple resistencia comprobada. Pega en 10-15 segundos.",
                "cure": "10-15 seg para pegar, 120°C temp. máxima",
                "restriction": ""
            },
            {
                "name": "Super Bonder Mini Duo",
                "subtitle": "2 tubos de 1g siempre frescos",
                "desc": "Reparaciones rápidas en el hogar: manijas, adornos, calzado. Pegado de porcelana, cerámica, metal, plástico y cuero. Cliente que no necesita mucho volumen pero quiere calidad.",
                "app": "Regalo o complemento de compra para llevar a casa. Ideal para guardar en cajón de herramientas del hogar.",
                "benefit": "La solución doméstica que siempre funciona, sin que se seque antes de usarla. Presentación en 2 tubos separados siempre frescos.",
                "cure": "Pega al instante, 120°C temp. máxima, -54°C a 120°C resistencia",
                "restriction": ""
            },
            {
                "name": "SB Flex Gel",
                "subtitle": "Cianoacrilato flexible con infusión de hule",
                "desc": "Pegar calzado, suelas de zapatos o materiales de hule. Reparar artículos de cuero, carteras, correas o tapicería. Superficies verticales donde el líquido resbalaría.",
                "app": "Materiales porosos que absorben el pegante líquido. Cuando se necesita que la unión sea flexible, no rígida.",
                "benefit": "Para todo lo que se mueve, dobla, flexiona o vibra. Fórmula en gel no escurre. Infusión de hule: unión flexible y resistente al impacto.",
                "cure": "30-60 seg presión mínima, 3g presentación",
                "restriction": ""
            }
        ]
    },
    "Siliconas SuperFlex": {
        "icon": "fa-wind",
        "products": [
            {
                "name": "SuperFlex Negra",
                "subtitle": "Sellador adhesivo de poliuretano",
                "desc": "Sellar empaques de puertas o ventanas de vehículos. Fijar o sellar parabrisas y faros en ensambles mecánicos. Juntas de dilatación en molduras de carrocería.",
                "app": "Reparar filtraciones de agua del vehículo. Color negro que no se nota en aplicaciones automotrices.",
                "benefit": "Un sello que dura tanto como el vehículo. Color negro estable, no amarilla ni se decolora con UV. No se endurece, encoge ni agrieta.",
                "cure": "15 min forma piel, 24h curado total, 50ml",
                "restriction": ""
            },
            {
                "name": "SuperFlex Roja",
                "subtitle": "Silicona de alta temperatura",
                "desc": "Formación de juntas en tapas de válvulas y balancines. Sellado de depósitos de aceite, bombas de agua y colectores. Sistemas de escape y conductos de alta temperatura.",
                "app": "Hornos industriales, calderas y electrodomésticos de calefacción. Selladores de bridas en motores de alto rendimiento.",
                "benefit": "En el motor, no hay segunda opción. Solo roja. Resiste hasta 316°C. Resistente al aceite de motor. Impermeable y flexible.",
                "cure": "10-15 min forma piel, 24h curado total, 316°C temp. máxima",
                "restriction": ""
            },
            {
                "name": "SuperFlex Transparente",
                "subtitle": "Silicona multiusos certificada",
                "desc": "Sello de ventanas, marcos y divisiones de baño. Reparar juntas de tinas, lavamanos o lavaplatos. Artesanías, maquetas, bisutería y manualidades.",
                "app": "Sellado de grietas en superficies de cocina. Aplicaciones donde el color no debe notarse.",
                "benefit": "La silicona que no se nota pero sí se siente. Certificada ANSI/NSF Standard 51 para equipos de alimentos. No escurre durante el secado.",
                "cure": "15 min forma piel, 70ml, 24 meses validez",
                "restriction": ""
            }
        ]
    },
    "Accesorios": {
        "icon": "fa-tools",
        "products": [
            {
                "name": "Removedor de Pegamento",
                "subtitle": "Antídoto oficial del Super Bonder",
                "desc": "Dedos pegados accidentalmente con Super Bonder. Derrames sobre muebles o superficies. Objetos mal pegados que necesitan corrección. Residuos de etiquetas adhesivas.",
                "app": "Manchas de pegamento en ropa o tejidos. Venta cruzada perfecta con cualquier Super Bonder.",
                "benefit": "El antídoto oficial del Super Bonder. Si vendiste el pegante, vende el removedor. Fórmula en gel no escurre en posición vertical.",
                "cure": "5g presentación, 18 meses validez",
                "restriction": "La acetona puede dañar pinturas y plásticos. El Removedor está formulado específicamente para cianocrilatos."
            }
        ]
    }
}

brand_data["loctite"]["categories"] = [
    {"name": cat, "icon": data["icon"], "products": data["products"]}
    for cat, data in loctite_products.items()
]

# Guardar como JSON
output_path = r"C:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\brand_data.json"
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(brand_data, f, ensure_ascii=False, indent=2)

print(f"Datos guardados en: {output_path}")
print(f"Loctite: {len(brand_data['loctite']['categories'])} categorías, {sum(len(c['products']) for c in brand_data['loctite']['categories'])} productos")
