// ═══════════════════════════════════════════════════════════
// SIMULADOR AVANZADO – VISITA PDV (ROL: LÍDER)
// ═══════════════════════════════════════════════════════════

let simState = {
    rep: 50, impact: 50, compliance: 0, control: 50, score: 0,
    currentStage: 0, attempt: parseInt(localStorage.getItem('sim_attempts') || '0') + 1,
    answers: [], isPaused: false
};

const simStages = [
    { // Stage 1: Bienvenida
        icon: '🎯', title: 'Etapa 1: Bienvenida',
        desc: '👔 Encargado del PDV te observa al llegar',
        options: [
            { letter: 'A', text: '"Buenas tardes, vengo a revisar el punto de venta y validar cómo están las categorías actualmente"', type: 'incorrect', effects: {rep:-10, compliance:5}, feedback: 'No hay presentación formal' },
            { letter: 'B', text: '"Buenas tardes, soy asesor comercial y trabajo con marcas de adhesivos y selladores en este punto"', type: 'partial', effects: {rep:5, compliance:10}, feedback: 'Presentación básica sin mencionar marcas clave' },
            { letter: 'C', text: '"Buenas tardes, bienvenido, soy [nombre], líder del canal consumo y manejo marcas como Sista y Pattex en este PDV"', type: 'correct', effects: {rep:15, impact:5, compliance:20, control:10}, feedback: 'Presentación completa con rol y marcas' }
        ]
    },
    { // Stage 2: Información del PDV
        icon: '📊', title: 'Etapa 2: Información del PDV',
        desc: '👔 Encargado: "¿Cómo vamos en desempeño del punto de venta este mes?"',
        options: [
            { letter: 'A', text: '"En este momento no tengo cifras claras, pero el comportamiento general ha sido relativamente estable"', type: 'incorrect', effects: {rep:-10, control:-5}, feedback: 'Falta de conocimiento del negocio' },
            { letter: 'B', text: '"El punto de venta mantiene un comportamiento positivo con oportunidades de mejora en varias categorías"', type: 'partial', effects: {rep:5, compliance:10}, feedback: 'Vago sin datos específicos' },
            { letter: 'C', text: '"El punto de venta tiene cumplimiento cercano al 85%, con foco en selladores y oportunidad en rotación"', type: 'correct', effects: {rep:15, impact:5, compliance:20, control:10}, feedback: 'Dato concreto con foco de acción' }
        ]
    },
    { // Event 1: Comprador interviene
        icon: '🧍', title: '🎲 Evento Aleatorio 1: Interacción Real',
        desc: '🧍 Comprador en tienda: "Estoy buscando algo para sellar una ventana porque entra agua"',
        options: [
            { letter: 'A', text: '"Puedes revisar las opciones disponibles en ese pasillo según el tipo de producto que necesites"', type: 'incorrect', effects: {impact:-15, control:-10}, feedback: 'No hay asesoría directa al cliente' },
            { letter: 'B', text: '"Claro, tenemos varias opciones disponibles dependiendo del uso que necesites para ese tipo de reparación"', type: 'partial', effects: {impact:5, control:5}, feedback: 'Atención genérica sin recomendación' },
            { letter: 'C', text: '"Claro, para ese caso recomiendo un sellador como Sista por su resistencia al agua y uso en exteriores"', type: 'correct', effects: {impact:20, rep:5, control:10}, feedback: 'Recomendación específica de marca' }
        ]
    },
    { // Stage 3: Categorías
        icon: '📦', title: 'Etapa 3: Categorías',
        desc: '👔 Encargado: "¿Cómo ves el comportamiento de las categorías?"',
        options: [
            { letter: 'A', text: '"Las categorías están funcionando de forma general sin cambios relevantes en su comportamiento actual"', type: 'incorrect', effects: {rep:-10, compliance:5}, feedback: 'Sin análisis de categorías' },
            { letter: 'B', text: '"Las categorías tienen comportamientos distintos dependiendo de la rotación y la demanda del cliente"', type: 'partial', effects: {rep:5, compliance:10}, feedback: 'General sin datos específicos' },
            { letter: 'C', text: '"Selladores lideran en participación, seguidos por adhesivos y epóxicos, con buena rotación en montaje"', type: 'correct', effects: {rep:15, impact:10, compliance:20, control:10}, feedback: 'Análisis detallado por categoría' }
        ]
    },
    { // Event 2: Objeción de precio
        icon: '💵', title: '🎲 Evento Aleatorio 2: Objeción de Precio',
        desc: '🧍 Comprador: "He visto una opción más económica y no sé si valga la pena pagar más"',
        options: [
            { letter: 'A', text: '"Puedes considerar esa opción si buscas algo funcional sin necesidad de mayor durabilidad"', type: 'incorrect', effects: {impact:-20}, feedback: 'Valida la competencia barata' },
            { letter: 'B', text: '"La diferencia está en la calidad y desempeño, pero ambas opciones pueden cumplir dependiendo del uso"', type: 'partial', effects: {impact:5}, feedback: 'Neutral, no defiende el valor' },
            { letter: 'C', text: '"La diferencia está en la durabilidad y resistencia, este producto evita filtraciones y reduce mantenimiento"', type: 'correct', effects: {impact:20, rep:5, control:10}, feedback: 'Argumento de valor claro' }
        ]
    },
    { // Stage 4: Novedades
        icon: '🔍', title: 'Etapa 4: Novedades',
        desc: '👔 Encargado: "¿Qué novedades identificas en el punto de venta?"',
        options: [
            { letter: 'A', text: '"No se identifican cambios relevantes en el comportamiento actual del punto de venta en este momento"', type: 'incorrect', effects: {rep:-10}, feedback: 'Sin observación del PDV' },
            { letter: 'B', text: '"Se evidencian algunos movimientos en inventarios y cambios leves en la rotación de ciertos productos"', type: 'partial', effects: {rep:5}, feedback: 'Observación vaga' },
            { letter: 'C', text: '"Se identifican agotados, buena rotación en selladores y presión de competencia en precios y exhibición"', type: 'correct', effects: {rep:15, compliance:20, control:10}, feedback: 'Observaciones concretas y accionables' }
        ]
    },
    { // Stage 5: Recorrido
        icon: '🚶', title: 'Etapa 5: Recorrido',
        desc: '👔 Encargado: "Revisemos el lineal y las exhibiciones"',
        options: [
            { letter: 'A', text: '"Podemos dejar la revisión para otro momento y enfocarnos en otros temas más relevantes"', type: 'incorrect', effects: {rep:-20, control:-10}, feedback: 'Evita el recorrido' },
            { letter: 'B', text: '"Claro, podemos hacer una revisión general para validar la organización del punto de venta actual"', type: 'partial', effects: {rep:5}, feedback: 'Acepta pero sin estructura' },
            { letter: 'C', text: '"Iniciemos desde el lineal principal para validar participación, exhibiciones adicionales y presencia de competencia"', type: 'correct', effects: {rep:20, compliance:20, control:15}, feedback: 'Recorrido estructurado y completo' }
        ]
    },
    { // Stage 6: Estrategias
        icon: '📋', title: 'Etapa 6: Estrategias',
        desc: 'Definición de acciones para mejorar el punto de venta',
        options: [
            { letter: 'A', text: '"Podemos mantener la estrategia actual sin realizar cambios en la forma de abordar al cliente"', type: 'incorrect', effects: {impact:-20}, feedback: 'Sin iniciativa de mejora' },
            { letter: 'B', text: '"Podemos mejorar la recomendación de productos para generar mayor interés en los clientes del punto"', type: 'partial', effects: {impact:5}, feedback: 'Idea genérica sin plan' },
            { letter: 'C', text: '"Debemos fortalecer argumentación, ejecución en punto y análisis de competencia para mejorar conversión"', type: 'correct', effects: {impact:25, rep:10, control:10}, feedback: 'Plan estratégico completo' }
        ]
    },
    { // Stage 7: Cierre
        icon: '🤝', title: 'Etapa 7: Cierre',
        desc: '👔 Encargado y 🧍 comprador presentes — Momento de cerrar la visita',
        options: [
            { letter: 'A', text: '"Bueno, cualquier novedad podemos revisarla en otra visita según disponibilidad del punto de venta"', type: 'incorrect', effects: {impact:-30, rep:-10}, feedback: 'Cierre débil sin compromisos' },
            { letter: 'B', text: '"Quedo atento a cualquier requerimiento adicional que se presente en el punto de venta"', type: 'partial', effects: {impact:5, rep:5}, feedback: 'Pasivo sin acciones concretas' },
            { letter: 'C', text: '"Muchas gracias por el espacio, ¿puedo apoyar en algo más? Dejo oportunidades registradas para seguimiento"', type: 'correct', effects: {impact:30, rep:20, compliance:20, control:10}, feedback: 'Cierre profesional con seguimiento' }
        ]
    }
];

function simStartGame() {
    simState = { rep:50, impact:50, compliance:0, control:50, score:0, currentStage:0,
        attempt: parseInt(localStorage.getItem('sim_attempts')||'0')+1, answers:[], isPaused:false };
    document.getElementById('sim-video-promo').classList.add('hidden');
    document.getElementById('sim-hud').classList.remove('hidden');
    document.getElementById('sim-game-area').classList.remove('hidden');
    document.getElementById('sim-controls').classList.remove('hidden');
    document.getElementById('sim-attempt-label').textContent = 'Intento #' + simState.attempt;
    simUpdateHUD();
    simLoadStage(0);
}

function simUpdateHUD() {
    document.getElementById('sim-rep').textContent = simState.rep;
    document.getElementById('sim-impact').textContent = simState.impact;
    document.getElementById('sim-compliance').textContent = simState.compliance + '%';
    document.getElementById('sim-control').textContent = simState.control;
    simState.score = Math.round((simState.rep + simState.impact + simState.compliance + simState.control) / 4);
    document.getElementById('sim-score').textContent = simState.score;
    const pct = ((simState.currentStage) / simStages.length * 100).toFixed(0);
    document.getElementById('sim-progress-bar').style.width = pct + '%';
    document.getElementById('sim-stage-label').textContent = 'Etapa ' + (simState.currentStage+1) + ' de ' + simStages.length;
}

function simLoadStage(idx) {
    if (idx >= simStages.length) { simShowResults(); return; }
    const stage = simStages[idx];
    document.getElementById('sim-stage-icon').textContent = stage.icon;
    document.getElementById('sim-stage-title').textContent = stage.title;
    document.getElementById('sim-stage-desc').textContent = stage.desc;
    const optDiv = document.getElementById('sim-options');
    optDiv.innerHTML = '';
    const colors = { correct: 'green', partial: 'amber', incorrect: 'red' };
    stage.options.forEach((opt, i) => {
        const bgColors = { correct: 'from-green-50 to-emerald-50 border-green-200 hover:border-green-400', partial: 'from-amber-50 to-yellow-50 border-amber-200 hover:border-amber-400', incorrect: 'from-red-50 to-rose-50 border-red-200 hover:border-red-400' };
        const btn = document.createElement('div');
        btn.className = `bg-gradient-to-r ${bgColors[opt.type]} border-2 rounded-xl p-4 cursor-pointer transition-all hover:shadow-md`;
        btn.innerHTML = `<div class="flex items-start gap-3"><div class="w-8 h-8 rounded-full bg-white flex items-center justify-center font-bold text-sm flex-shrink-0">${opt.letter}</div><div class="flex-1"><p class="text-sm text-slate-700">${opt.text}</p></div></div>`;
        btn.onclick = () => simSelectOption(idx, i);
        optDiv.appendChild(btn);
    });
    simUpdateHUD();
}

function simSelectOption(stageIdx, optIdx) {
    const stage = simStages[stageIdx];
    const opt = stage.options[optIdx];
    // Apply effects
    if(opt.effects.rep) simState.rep = Math.max(0, Math.min(100, simState.rep + opt.effects.rep));
    if(opt.effects.impact) simState.impact = Math.max(0, Math.min(100, simState.impact + opt.effects.impact));
    if(opt.effects.compliance) simState.compliance = Math.min(100, simState.compliance + opt.effects.compliance);
    if(opt.effects.control) simState.control = Math.max(0, Math.min(100, simState.control + opt.effects.control));
    simState.answers.push({ stage: stage.title, type: opt.type, feedback: opt.feedback, effects: opt.effects });
    // Show feedback
    document.getElementById('sim-game-area').classList.add('hidden');
    document.getElementById('sim-feedback').classList.remove('hidden');
    const icons = { correct: '✅', partial: '⚠️', incorrect: '❌' };
    const titles = { correct: '¡Correcta!', partial: 'Parcialmente Correcta', incorrect: 'Incorrecta' };
    const borders = { correct: 'border-green-300', partial: 'border-amber-300', incorrect: 'border-red-300' };
    document.getElementById('sim-feedback').className = `bg-white rounded-2xl shadow-lg border-2 p-6 mb-6 text-center ${borders[opt.type]}`;
    document.getElementById('sim-feedback-icon').textContent = icons[opt.type];
    document.getElementById('sim-feedback-title').textContent = titles[opt.type];
    document.getElementById('sim-feedback-text').textContent = opt.feedback;
    const effectsDiv = document.getElementById('sim-feedback-effects');
    effectsDiv.innerHTML = '';
    const effectIcons = { rep: '👔', impact: '💰', compliance: '📊', control: '🧠' };
    Object.entries(opt.effects).forEach(([key, val]) => {
        const span = document.createElement('span');
        span.className = `px-3 py-1 rounded-full text-sm font-semibold ${val >= 0 ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`;
        span.textContent = `${effectIcons[key]} ${val >= 0 ? '+' : ''}${val}`;
        effectsDiv.appendChild(span);
    });
    simUpdateHUD();
}

function simNextStage() {
    document.getElementById('sim-feedback').classList.add('hidden');
    document.getElementById('sim-game-area').classList.remove('hidden');
    simState.currentStage++;
    simLoadStage(simState.currentStage);
}

function simShowResults() {
    document.getElementById('sim-hud').classList.add('hidden');
    document.getElementById('sim-game-area').classList.add('hidden');
    document.getElementById('sim-controls').classList.add('hidden');
    document.getElementById('sim-results-screen').classList.remove('hidden');
    const final = Math.round((simState.rep + simState.impact + simState.compliance + simState.control) / 4);
    document.getElementById('sim-final-score').textContent = final;
    document.getElementById('sim-final-rep').textContent = simState.rep;
    document.getElementById('sim-final-impact').textContent = simState.impact;
    document.getElementById('sim-final-compliance').textContent = simState.compliance + '%';
    document.getElementById('sim-final-control').textContent = simState.control;
    const circle = document.getElementById('sim-result-circle');
    const colors = final >= 75 ? 'border-green-500 bg-green-50' : final >= 50 ? 'border-amber-500 bg-amber-50' : 'border-red-500 bg-red-50';
    circle.className = `inline-flex items-center justify-center w-32 h-32 rounded-full border-4 mb-4 ${colors}`;
    const titles = final >= 75 ? '🏆 ¡Excelente Líder!' : final >= 50 ? '👍 Buen Desempeño' : '📚 Necesitas Práctica';
    document.getElementById('sim-result-title').textContent = titles;
    document.getElementById('sim-result-subtitle').textContent = `Intento #${simState.attempt} · Correctas: ${simState.answers.filter(a=>a.type==='correct').length} · Parciales: ${simState.answers.filter(a=>a.type==='partial').length} · Incorrectas: ${simState.answers.filter(a=>a.type==='incorrect').length}`;
    // Breakdown
    const bd = document.getElementById('sim-breakdown');
    bd.innerHTML = '';
    simState.answers.forEach((a, i) => {
        const icons = { correct: '✅', partial: '⚠️', incorrect: '❌' };
        const bg = { correct: 'bg-green-50 border-green-200', partial: 'bg-amber-50 border-amber-200', incorrect: 'bg-red-50 border-red-200' };
        const row = document.createElement('div');
        row.className = `flex items-center justify-between p-3 rounded-lg border ${bg[a.type]}`;
        row.innerHTML = `<div class="flex items-center gap-3"><span class="text-lg">${icons[a.type]}</span><div><div class="text-sm font-semibold text-slate-700">${a.stage}</div><div class="text-xs text-slate-500">${a.feedback}</div></div></div><div class="text-xs text-slate-500">${Object.entries(a.effects).map(([k,v])=>`${v>=0?'+':''}${v}`).join(' | ')}</div>`;
        bd.appendChild(row);
    });
    localStorage.setItem('sim_attempts', simState.attempt);
}

function simPause() { simState.isPaused = !simState.isPaused; }
function simRestart() { document.getElementById('sim-results-screen').classList.add('hidden'); document.getElementById('sim-video-promo').classList.remove('hidden'); }
function simBackToMenu() { simRestart(); navigateTo('dashboard'); }
