filepath = r"c:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\Proyecto-Alejandra-Benedetti\app\templates\index.html"

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the start of the costos section
start_marker = '<!-- ═══════════════════════════════════════════════════════════ -->\n            <!-- BLOQUE 1: PROYECTO + COSTOS + ANÁLISIS DE RECURSOS -->'
end_marker = '\n        <!-- GUÍA DE APLICACIÓN -->'

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print(f"Could not find markers. start: {start_idx}, end: {end_idx}")
    exit(1)

# New content
new_section = '''            <!-- BLOQUE 1: RESUMEN DEL PROYECTO -->
            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                <!-- Card 1: Descripción -->
                <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6 hover:shadow-md transition-shadow">
                    <div class="flex items-center gap-3 mb-4">
                        <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                            <i class="fas fa-project-diagram text-blue-600"></i>
                        </div>
                        <h3 class="font-bold text-slate-800">Descripción</h3>
                    </div>
                    <p class="text-sm text-slate-600 mb-3">Sistema de inteligencia comercial para análisis de estantería</p>
                    <ul class="space-y-2 text-sm text-slate-700">
                        <li class="flex items-center gap-2"><i class="fas fa-check text-green-500 text-xs"></i> IA con visión computacional</li>
                        <li class="flex items-center gap-2"><i class="fas fa-check text-green-500 text-xs"></i> Analítica de datos (ABC + reportes)</li>
                        <li class="flex items-center gap-2"><i class="fas fa-check text-green-500 text-xs"></i> Dashboard de decisiones</li>
                    </ul>
                </div>

                <!-- Card 2: Estado -->
                <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6 hover:shadow-md transition-shadow">
                    <div class="flex items-center gap-3 mb-4">
                        <div class="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                            <i class="fas fa-clipboard-check text-green-600"></i>
                        </div>
                        <h3 class="font-bold text-slate-800">Estado Actual</h3>
                    </div>
                    <div class="space-y-3">
                        <div class="flex items-center justify-between text-sm">
                            <span class="text-slate-600">Progreso</span>
                            <span class="font-semibold text-green-700">&gt;50%</span>
                        </div>
                        <div class="w-full bg-slate-200 rounded-full h-2">
                            <div class="bg-green-600 h-2 rounded-full transition-all duration-1000" style="width:55%"></div>
                        </div>
                        <div class="flex items-center justify-between text-sm">
                            <span class="text-slate-600">Duración total</span>
                            <span class="font-semibold text-slate-800">10-12 semanas</span>
                        </div>
                        <div class="flex items-center justify-between text-sm">
                            <span class="text-slate-600">Enfoque</span>
                            <span class="font-semibold text-slate-800">MVP escalable</span>
                        </div>
                    </div>
                </div>

                <!-- Card 3: Inversión -->
                <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6 hover:shadow-md transition-shadow">
                    <div class="flex items-center gap-3 mb-4">
                        <div class="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
                            <i class="fas fa-dollar-sign text-amber-600"></i>
                        </div>
                        <h3 class="font-bold text-slate-800">Inversión</h3>
                    </div>
                    <div class="grid grid-cols-2 gap-3">
                        <div class="bg-blue-50 rounded-lg p-3 text-center">
                            <div class="text-xs text-blue-600 mb-1">Año 1</div>
                            <div class="text-xl font-bold text-blue-800">$34.5K</div>
                            <div class="text-xs text-blue-600 mt-1">Desarrollo + Infra</div>
                        </div>
                        <div class="bg-green-50 rounded-lg p-3 text-center">
                            <div class="text-xs text-green-600 mb-1">Año 2+</div>
                            <div class="text-xl font-bold text-green-800">$12K</div>
                            <div class="text-xs text-green-600 mt-1">Mantenimiento/año</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- BLOQUE 2: ANÁLISIS DE RECURSOS -->
            <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-6">
                <div class="flex items-center gap-3 mb-6">
                    <div class="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                        <i class="fas fa-users text-purple-600"></i>
                    </div>
                    <div>
                        <h3 class="font-bold text-slate-800 text-lg">Análisis de Recursos</h3>
                        <p class="text-sm text-slate-600">Comparación por perfil profesional</p>
                    </div>
                </div>

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <!-- Tabla de Perfiles -->
                    <div class="overflow-x-auto">
                        <table class="w-full text-sm">
                            <thead class="bg-slate-50 border-b border-slate-200">
                                <tr>
                                    <th class="px-4 py-3 text-left font-semibold text-slate-600">Perfil</th>
                                    <th class="px-4 py-3 text-center font-semibold text-slate-600">$/hora</th>
                                    <th class="px-4 py-3 text-center font-semibold text-slate-600">Prod.</th>
                                    <th class="px-4 py-3 text-center font-semibold text-slate-600">Riesgo</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr class="border-b border-slate-100 hover:bg-slate-50">
                                    <td class="px-4 py-3 text-slate-700">Junior</td>
                                    <td class="px-4 py-3 text-center text-slate-600">$15-25</td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-semibold">Baja</span></td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-semibold">Alto</span></td>
                                </tr>
                                <tr class="border-b border-slate-100 bg-green-50 hover:bg-green-100">
                                    <td class="px-4 py-3 text-slate-700 font-semibold">Semi Senior</td>
                                    <td class="px-4 py-3 text-center text-slate-600">$25-40</td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-amber-100 text-amber-700 rounded text-xs font-semibold">Media</span></td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-amber-100 text-amber-700 rounded text-xs font-semibold">Medio</span></td>
                                </tr>
                                <tr class="border-b border-slate-100 hover:bg-slate-50">
                                    <td class="px-4 py-3 text-slate-700">Senior</td>
                                    <td class="px-4 py-3 text-center text-slate-600">$40-60</td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-semibold">Alta</span></td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-semibold">Bajo</span></td>
                                </tr>
                                <tr class="hover:bg-slate-50">
                                    <td class="px-4 py-3 text-slate-700">Experto</td>
                                    <td class="px-4 py-3 text-center text-slate-600">$60-90</td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-semibold">Muy alta</span></td>
                                    <td class="px-4 py-3 text-center"><span class="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-semibold">Muy bajo</span></td>
                                </tr>
                            </tbody>
                        </table>
                    </div>

                    <!-- Lectura y Tiempos -->
                    <div class="space-y-4">
                        <div class="bg-slate-50 rounded-lg p-4">
                            <h4 class="text-sm font-bold text-slate-800 mb-2">Lectura Estratégica</h4>
                            <ul class="text-xs text-slate-600 space-y-1.5">
                                <li class="flex items-start gap-2"><i class="fas fa-arrow-right text-red-500 mt-0.5 text-xs"></i><span>Junior: barato pero lento (más horas = más costo oculto)</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-arrow-right text-blue-500 mt-0.5 text-xs"></i><span>Senior/Experto: rápido pero costoso</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-arrow-right text-green-500 mt-0.5 text-xs"></i><span class="font-semibold text-green-700">Semi senior: mejor balance costo/resultado</span></li>
                            </ul>
                        </div>

                        <div class="bg-white border border-slate-200 rounded-lg p-4">
                            <h4 class="text-sm font-bold text-slate-800 mb-3">Análisis de Tiempos</h4>
                            <div class="space-y-2">
                                <div class="flex justify-between items-center text-sm">
                                    <span class="text-slate-600">Solo Junior</span>
                                    <span class="font-semibold text-red-600">16-24 sem</span>
                                </div>
                                <div class="flex justify-between items-center bg-green-50 px-3 py-2 rounded-lg">
                                    <span class="text-slate-700 font-semibold">Semi Senior (actual)</span>
                                    <span class="font-semibold text-green-700">10-12 sem</span>
                                </div>
                                <div class="flex justify-between items-center text-sm">
                                    <span class="text-slate-600">Senior + equipo</span>
                                    <span class="font-semibold text-blue-600">8-10 sem</span>
                                </div>
                                <div class="flex justify-between items-center text-sm">
                                    <span class="text-slate-600">Experto</span>
                                    <span class="font-semibold text-purple-600">6-8 sem</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Conclusión -->
                <div class="mt-4 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-lg p-4 text-white">
                    <p class="text-sm leading-relaxed">El uso de perfiles intermedios permite alcanzar un equilibrio adecuado entre costo, tiempo y calidad, evitando sobrecostos y retrasos significativos.</p>
                </div>
            </div>

            <!-- BLOQUE 3: PROYECTO VS MERCADO -->
            <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-6">
                <div class="flex items-center gap-3 mb-6">
                    <div class="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
                        <i class="fas fa-balance-scale text-orange-600"></i>
                    </div>
                    <div>
                        <h3 class="font-bold text-slate-800 text-lg">Proyecto vs Mercado</h3>
                        <p class="text-sm text-slate-600">Comparación con soluciones: Infilect, ShelfWise, ParallelDots</p>
                    </div>
                </div>

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <!-- Tabla de Costo + Tiempo -->
                    <div>
                        <h4 class="font-bold text-slate-800 mb-4 flex items-center gap-2">
                            <i class="fas fa-clock text-primary text-sm"></i>
                            Costo y Tiempo de Implementación
                        </h4>
                        <div class="overflow-x-auto">
                            <table class="w-full text-sm">
                                <thead class="bg-slate-50 border-b border-slate-200">
                                    <tr>
                                        <th class="px-4 py-3 text-left font-semibold text-slate-600">Solución</th>
                                        <th class="px-4 py-3 text-center font-semibold text-slate-600">Costo Año 1</th>
                                        <th class="px-4 py-3 text-center font-semibold text-slate-600">Tiempo</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr class="border-b border-slate-100 hover:bg-slate-50">
                                        <td class="px-4 py-3 font-medium text-red-700">Infilect</td>
                                        <td class="px-4 py-3 text-center text-red-600 font-semibold">$70K-180K</td>
                                        <td class="px-4 py-3 text-center text-red-600">4-8 meses</td>
                                    </tr>
                                    <tr class="border-b border-slate-100 hover:bg-slate-50">
                                        <td class="px-4 py-3 font-medium text-green-700">ShelfWise</td>
                                        <td class="px-4 py-3 text-center text-green-600 font-semibold">$6K-18K</td>
                                        <td class="px-4 py-3 text-center text-green-600">1-2 meses</td>
                                    </tr>
                                    <tr class="border-b border-slate-100 hover:bg-slate-50">
                                        <td class="px-4 py-3 font-medium text-amber-700">ParallelDots</td>
                                        <td class="px-4 py-3 text-center text-amber-600 font-semibold">$45K-120K</td>
                                        <td class="px-4 py-3 text-center text-amber-600">3-6 meses</td>
                                    </tr>
                                    <tr class="bg-blue-50 hover:bg-blue-100">
                                        <td class="px-4 py-3 font-bold text-primary">Proyecto Actual</td>
                                        <td class="px-4 py-3 text-center text-primary font-bold">$34K</td>
                                        <td class="px-4 py-3 text-center text-primary font-bold">2-3 meses</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <div class="mt-4 bg-slate-50 rounded-lg p-4">
                            <h5 class="text-sm font-bold text-slate-800 mb-2">Interpretación</h5>
                            <ul class="text-xs text-slate-600 space-y-1.5">
                                <li class="flex items-start gap-2"><i class="fas fa-circle text-red-400 text-xs mt-1"></i><span>Soluciones corporativas: más lentas y costosas</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-circle text-green-400 text-xs mt-1"></i><span>Soluciones básicas: rápidas pero limitadas</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-circle text-blue-500 text-xs mt-1"></i><span class="font-semibold text-primary">Proyecto actual: balance óptimo</span></li>
                            </ul>
                        </div>
                    </div>

                    <!-- Complejidad vs Valor -->
                    <div>
                        <h4 class="font-bold text-slate-800 mb-4 flex items-center gap-2">
                            <i class="fas fa-brain text-primary text-sm"></i>
                            Complejidad vs Valor
                        </h4>
                        <div class="space-y-3">
                            <!-- Infilect -->
                            <div class="p-4 bg-red-50 rounded-lg border border-red-200">
                                <div class="text-sm font-semibold text-red-700 mb-2">Infilect</div>
                                <div class="space-y-2">
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Complejidad</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-red-500 h-2 rounded-full" style="width:90%"></div></div>
                                        <span class="text-xs font-bold text-red-700 w-12 text-right">Alta</span>
                                    </div>
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Valor</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-green-500 h-2 rounded-full" style="width:85%"></div></div>
                                        <span class="text-xs font-bold text-green-700 w-12 text-right">Alto</span>
                                    </div>
                                </div>
                            </div>
                            <!-- ShelfWise -->
                            <div class="p-4 bg-green-50 rounded-lg border border-green-200">
                                <div class="text-sm font-semibold text-green-700 mb-2">ShelfWise</div>
                                <div class="space-y-2">
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Complejidad</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-green-500 h-2 rounded-full" style="width:30%"></div></div>
                                        <span class="text-xs font-bold text-green-700 w-12 text-right">Baja</span>
                                    </div>
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Valor</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-amber-500 h-2 rounded-full" style="width:50%"></div></div>
                                        <span class="text-xs font-bold text-amber-700 w-12 text-right">Medio</span>
                                    </div>
                                </div>
                            </div>
                            <!-- ParallelDots -->
                            <div class="p-4 bg-amber-50 rounded-lg border border-amber-200">
                                <div class="text-sm font-semibold text-amber-700 mb-2">ParallelDots</div>
                                <div class="space-y-2">
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Complejidad</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-amber-500 h-2 rounded-full" style="width:70%"></div></div>
                                        <span class="text-xs font-bold text-amber-700 w-12 text-right">Media/Alta</span>
                                    </div>
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Valor</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-green-500 h-2 rounded-full" style="width:80%"></div></div>
                                        <span class="text-xs font-bold text-green-700 w-12 text-right">Alto</span>
                                    </div>
                                </div>
                            </div>
                            <!-- Proyecto Actual -->
                            <div class="p-4 bg-blue-50 rounded-lg border-2 border-primary">
                                <div class="text-sm font-bold text-primary mb-2">Proyecto Actual</div>
                                <div class="space-y-2">
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Complejidad</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-primary h-2 rounded-full" style="width:55%"></div></div>
                                        <span class="text-xs font-bold text-primary w-12 text-right">Media</span>
                                    </div>
                                    <div class="flex items-center gap-2">
                                        <span class="text-xs text-slate-500 w-20">Valor</span>
                                        <div class="flex-1 bg-slate-200 rounded-full h-2"><div class="bg-green-600 h-2 rounded-full" style="width:90%"></div></div>
                                        <span class="text-xs font-bold text-green-700 w-12 text-right">Alto</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="mt-4 bg-slate-50 rounded-lg p-4">
                            <h5 class="text-sm font-bold text-slate-800 mb-2">Análisis de Eficiencia</h5>
                            <ul class="text-xs text-slate-600 space-y-1.5">
                                <li class="flex items-start gap-2"><i class="fas fa-minus text-red-400 text-xs mt-1"></i><span>Infilect: alto costo + largo tiempo</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-minus text-green-400 text-xs mt-1"></i><span>ShelfWise: bajo costo + menor profundidad</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-minus text-amber-400 text-xs mt-1"></i><span>ParallelDots: costo alto + complejidad media</span></li>
                                <li class="flex items-start gap-2"><i class="fas fa-check text-blue-500 text-xs mt-1"></i><span class="font-semibold text-primary">Proyecto: costo intermedio + tiempo competitivo + valor directo</span></li>
                            </ul>
                        </div>
                    </div>
                </div>

                <!-- Conclusión Global -->
                <div class="mt-6 bg-gradient-to-r from-blue-700 to-indigo-700 rounded-xl p-6 text-white">
                    <div class="flex items-center gap-3 mb-4">
                        <i class="fas fa-trophy text-2xl"></i>
                        <h4 class="text-lg font-bold">Conclusión Global</h4>
                    </div>
                    <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                        <div class="flex items-center gap-2 text-sm"><i class="fas fa-check-circle text-green-300"></i><span>Balance costo-tiempo-calidad</span></div>
                        <div class="flex items-center gap-2 text-sm"><i class="fas fa-check-circle text-green-300"></i><span>Implementación ágil</span></div>
                        <div class="flex items-center gap-2 text-sm"><i class="fas fa-check-circle text-green-300"></i><span>Menor dependencia externa</span></div>
                        <div class="flex items-center gap-2 text-sm"><i class="fas fa-check-circle text-green-300"></i><span>Mayor alineación con negocio</span></div>
                    </div>
                    <div class="bg-white/10 rounded-lg p-4">
                        <p class="text-sm italic leading-relaxed">"El proyecto se posiciona como una solución eficiente al equilibrar costo, tiempo de implementación y capacidad analítica, permitiendo obtener beneficios operativos en el corto plazo sin incurrir en inversiones elevadas o complejidades innecesarias."</p>
                    </div>
                </div>
            </div>

            <!-- Botones de acción -->
            <div class="flex justify-center gap-3">
                <button onclick="window.print()" class="bg-primary text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-800 transition-colors flex items-center gap-2">
                    <i class="fas fa-print"></i> Imprimir
                </button>
                <button onclick="navigateTo('dashboard')" class="bg-slate-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-slate-700 transition-colors flex items-center gap-2">
                    <i class="fas fa-home"></i> Inicio
                </button>
            </div>
'''

# Replace content
new_content = content[:start_idx] + new_section + content[end_idx:]

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)

print(f"Replaced {len(content) - len(new_content)} chars")
print("Done!")
