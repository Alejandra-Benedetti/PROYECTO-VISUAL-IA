# 🎉 Nueva Interfaz Mejorada - Plataforma de Análisis Retail

## ¡Bienvenido a la Nueva Experiencia de Usuario!

Hemos rediseñado completamente la interfaz para crear una experiencia más intuitiva y profesional con un **menú de navegación lateral** que integra todas las funcionalidades del proyecto.

---

## 🚀 Cómo Ejecutar la Aplicación

```bash
cd "c:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\Proyecto-Alejandra-Benedetti"
python app/webapp_gemini.py
```

La aplicación estará disponible en: **http://localhost:5050**

---

## 📋 Estructura del Menú

### 1. **🏠 Inicio**
- Vista de bienvenida con tarjetas interactivas
- Acceso rápido a todos los módulos
- Estadísticas generales del proyecto

### 2. **👥 Equipo de Trabajo**
- Tarjetas profesionales del equipo
- Roles y especialidades
- Información del equipo de desarrollo

### 3. **🤖 Chatbot de Productos**
- Interfaz de chat interactiva
- Consultas rápidas predefinidas
- Información del dataset y productos
- **Nota:** Actualmente usa respuestas simuladas. Para integración con IA real, conectar con API de Gemini u otro modelo.

### 4. **📊 Metodología ABC**
- Explicación detallada de la clasificación ABC
- **Clase A:** Productos de alta prioridad (70-80% valor, 10-20% items)
- **Clase B:** Productos de prioridad media (15-20% valor, 30% items)
- **Clase C:** Productos de baja prioridad (5-10% valor, 50-60% items)
- Aplicación práctica en el proyecto

### 5. **🎮 Simulador del Vendedor**
- **Juego interactivo cronometrado**
- 5 escenarios de venta reales
- 60 segundos por escenario
- Sistema de puntuación (máximo 100 puntos)
- Retroalimentación inmediata por decisión
- Desglose de resultados al final

#### Escenarios del Juego:
1. **Cliente con Prisa** - Eficiencia en el servicio
2. **Cliente Indeciso** - Venta consultiva
3. **Queja de Precio** - Justificación de valor
4. **Venta Cruzada** - Oportunidades de venta adicional
5. **Cliente Molesto** - Manejo de conflictos

### 6. **🏪 Análisis de Estantería**
- **Integrado directamente en la interfaz** (iframe)
- Subida de imágenes con drag & drop
- Análisis con Gemini Vision + Ollama
- Descarga de reportes Excel
- Progreso en tiempo real

### 7. **📄 Informe Técnico**
- Acceso al informe completo del proyecto
- Documentación de 1137 líneas
- Navegación lateral por secciones
- Estadísticas y métricas del pipeline

---

## 🎨 Características del Diseño

### Paleta de Colores
- **Primario:** Azul (#1e40af)
- **Secundario:** Verde (#059669)
- **Acento:** Púrpura (#7c3aed)
- **Advertencia:** Ámbar (#f59e0b)

### Tecnologías Utilizadas
- **Frontend:** HTML5 + Tailwind CSS + Vanilla JavaScript
- **Iconos:** Font Awesome 6
- **Backend:** Flask (Python 3.11)
- **IA:** Gemini Vision + Ollama VLM

### Funcionalidades Interactivas
- ✅ Navegación lateral con menú colapsable (móvil/desktop)
- ✅ Transiciones suaves entre secciones
- ✅ Tarjetas con efectos hover
- ✅ Chatbot interactivo
- ✅ Juego del vendedor con timer y puntuación
- ✅ Análisis de estantería integrado
- ✅ Diseño responsive

---

## 🎯 Simulador del Vendedor - Cómo Jugar

1. **Haz clic** en "Simulador del Vendedor" en el menú
2. **Presiona** "Iniciar Simulación"
3. **Lee** el escenario de venta presentado
4. **Selecciona** la mejor opción entre las 3 alternativas
5. **Recibe** retroalimentación inmediata
6. **Completa** los 5 escenarios y ve tu puntaje final

### Puntuación:
- **100 pts:** ¡Perfecto! Eres un vendedor experto 🏆
- **80-99 pts:** ¡Excelente! Dominas las técnicas ⭐
- **60-79 pts:** ¡Bien hecho! Vas por buen camino 👍
- **40-59 pts:** Regular. Hay espacio para mejorar 📊
- **<40 pts:** Necesitas practicar más. ¡No te rindas! 💪

---

## 📂 Archivos Modificados/Creados

### Nuevos Archivos:
- `app/templates/index_v3.html` - Nueva interfaz principal con menú

### Archivos Modificados:
- `app/webapp_gemini.py` - Actualizado para servir index_v3.html como default
  - Nueva ruta `/estanteria` para el análisis de estanterías
  - Ruta `/` ahora sirve la nueva interfaz

### Archivos Originales (Intactos):
- `app/templates/index_v2.html` - Análisis de estantería (ahora en `/estanteria`)
- `informe_estanterias.html` - Informe técnico (accesible en `/informe`)

---

## 🔧 Personalización

### Modificar Respuestas del Chatbot
Edita el objeto `botResponses` en `index_v3.html` (línea ~775):
```javascript
const botResponses = {
    'producto': 'Tu respuesta aquí...',
    'precio': 'Tu respuesta aquí...',
    // etc.
};
```

### Agregar Escenarios al Simulador
Añade más objetos al array `scenarios` en `index_v3.html` (línea ~805):
```javascript
{
    title: "Nuevo Escenario",
    description: "Descripción del escenario...",
    choices: [
        { text: "Opción 1", points: 25, feedback: "Retroalimentación" },
        { text: "Opción 2", points: 15, feedback: "Retroalimentación" },
        { text: "Opción 3", points: 5, feedback: "Retroalimentación" }
    ]
}
```

---

## 🚀 Próximos Pasos Sugeridos

1. **Integrar Chatbot con IA Real:** Conectar con API de Gemini o OpenAI
2. **Base de Datos de Productos:** Agregar información real de productos y precios
3. **Más Escenarios de Venta:** Crear 10-15 escenarios adicionales
4. **Sistema de Leaderboard:** Guardar mejores puntajes del simulador
5. **Exportar Resultados:** Permitir descargar resultados del simulador en PDF

---

## 📞 Soporte

Para preguntas o sugerencias sobre la nueva interfaz, contactar al equipo de desarrollo.

---

**Versión:** 2.0  
**Fecha:** Abril 2026  
**Desarrollado para:** Proyecto Alejandra Benedetti
