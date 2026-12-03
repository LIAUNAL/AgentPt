# Agentes de <abbr title="Inteligencia Artificial">IA</abbr> en el ciclo de vida del desarrollo de software

Deck de propuesta y entendimiento sobre la implementación de agentes de <abbr title="Inteligencia Artificial">IA</abbr> en el ciclo de vida del desarrollo de software (<abbr title="Software Development Life Cycle (ciclo de vida del desarrollo de software)">Software Development Life Cycle (SDLC)</abbr>), del Laboratorio de Inteligencia Artificial de la Universidad Nacional de Colombia sede Manizales.

**Presentación en vivo: https://liaunal.github.io/AgentPt/**

Este repositorio es únicamente para `index.html`.

## Qué es

Un <abbr title="HyperText Markup Language (lenguaje de marcado de hipertexto)">HTML</abbr> independiente (<abbr title="HyperText Markup Language (lenguaje de marcado de hipertexto)">HTML</abbr> + <abbr title="Cascading Style Sheets (hojas de estilo en cascada)">CSS</abbr> + <abbr title="JavaScript (lenguaje de programación del navegador)">JS</abbr>, sin build ni dependencias), construido de forma incremental, que desarrolla la propuesta de adopción de agentes en el <abbr title="Software Development Life Cycle (ciclo de vida del desarrollo de software)">SDLC</abbr>: motivación, evidencia con métricas citadas, riesgos y la respuesta metodológica, hasta el stack <abbr title="Stack de especificaciones del deck que teje cada etapa del ciclo con su herramienta ('SPEC' = especificaciones, 'WEAVER' = tejedor)">SPEC-WEAVER</abbr>. 43 slides organizados en 6 módulos (portada + 42 diapositivas).

## Contenido

| # | Módulo | Tema |
|---|--------|------|
| 1 | Motivación | Ciclo de vida tradicional y su reconstrucción con <abbr title="Inteligencia Artificial">IA</abbr> |
| 2 | Perfiles en evolución | Perfiles tradicionales, <abbr title="Product Owner (dueño del producto)">Product Owner (PO)</abbr>/analistas de requerimientos y reparto <abbr title="Inteligencia Artificial">IA</abbr>/humano por etapa |
| 3 | Chat vs Agente | Diferencia chat/agente y benchmarks de agentes de código en el mercado (pagos y gratuitos) |
| 4 | Evidencia | Estadísticas citadas de productividad y adopción, matices de contexto, efecto amplificador de la <abbr title="Inteligencia Artificial">IA</abbr> y riesgos consolidados |
| 5 | La respuesta | Contexto amplio necesario, ingeniería aplicada a la <abbr title="Inteligencia Artificial">IA</abbr>, ecosistema de piezas y vínculo requisitos→código, con capturas reales del flujo brief→<abbr title="Product Requirements Document (documento de requisitos de producto)">Product Requirements Document (PRD)</abbr>→épicas→memoria |
| 6 | <abbr title="Stack de especificaciones del deck que teje cada etapa del ciclo con su herramienta ('SPEC' = especificaciones, 'WEAVER' = tejedor)">UN-SpecWeaver</abbr> | El stack: qué herramientas ya se conectan y cuáles están en roadmap, más un tutorial práctico con el <abbr title="Command-Line Interface (interfaz de línea de comandos)">CLI</abbr> y comandos "/" reales, capturas del dashboard y el video completo del caso Sistema de Créditos y Becas |

Cierra siempre con las diapositivas de **Fuentes** (repartidas en varias si la lista no cabe en una), con la cita completa de cada estadística usada en el deck.

## Navegación

| Acción | Teclas |
|--------|--------|
| Siguiente slide | `→`, `PageDown`, `Espacio` |
| Slide anterior | `←`, `PageUp`, `Mayús+Espacio` |
| Primer / último slide | `Home` / `End` |
| Ocultar o mostrar la barra de módulos | `f` |

Con el video enfocado, `Espacio` y las flechas controlan el reproductor en vez de cambiar de slide; al salir de su diapositiva, el video se pausa.

También hay botones de flecha atrás/adelante y contador en la esquina inferior derecha, y una barra superior con los módulos.

Cada diapositiva tiene enlace directo: el número que muestra el contador va tras `#` en la dirección (por ejemplo, `https://liaunal.github.io/AgentPt/#12` abre la 12). La dirección se actualiza sola al navegar, así que basta copiarla para compartir la diapositiva que se está viendo.

En móvil y tablet: desliza el dedo a izquierda o derecha para cambiar de slide. El scroll vertical, la barra de módulos y el video no cuentan como deslizamiento.

## Responsive

Se adapta a la ventana sin configuración extra:

- **Escritorio (desde 1041 × 561 px):** texto a la izquierda, diagrama a la derecha. Todo el deck escala en proporción a la ventana —texto, márgenes y figuras a la vez—, así que cada slide cabe entero, sin scroll, lo mismo en un portátil de 1280 × 720 que en un proyector de 1920 × 1080 o una pantalla 4K.
- **Ventana angosta o tablet horizontal (hasta 1040 px de ancho):** mismo layout con tipografía reducida y scroll dentro del panel de texto si hace falta.
- **Tablet vertical y móvil:** una sola columna (texto arriba, diagrama abajo) con scroll dentro del slide.
- **Menos de 760 px de ancho:** se oculta el título del pie.
- **Móvil (≤560 px):** tipografía, logos y botones más pequeños.
- **Móvil horizontal (alto ≤520 px):** modo compacto para no perder el cuerpo del slide.

En escritorio el tamaño del texto lo fija la ventana: el zoom del navegador no lo agranda mientras el deck quepa (hasta unos 1080 × 675 px equivalentes); por debajo, el texto deja de encoger y vuelve el scroll.

## Exportar a PDF

Con el deck abierto, imprime la página (`Ctrl+P` o `Cmd+P`) y elige «Guardar como PDF»: salen todas las diapositivas, una por página en 16:9, sin la barra de módulos ni el pie. En papel, cada diapositiva se ajusta a una hoja apaisada.

El video queda como imagen fija, con el enlace para verlo en la web. Probado en Chrome.

## Ejecutar localmente

No requiere instalación ni build. Cualquier servidor estático sirve:

```bash
git clone https://github.com/GCPDSLAB/AgentPt.git
cd AgentPt
python3 -m http.server 8000
```

Abre http://localhost:8000/.

## Estructura

```
index.html             # Deck de la propuesta (43 slides, 6 módulos)
assets/css/styles.css  # Estilos y tema visual compartido
assets/js/app.js       # Navegacion, teclado y contador
assets/images/         # Logos, iconos y capturas usadas en las diapositivas
.github/workflows/     # Despliegue automatico a GitHub Pages
```

## Despliegue

Cada push a `main` dispara el workflow [`pages.yml`](.github/workflows/pages.yml), que publica el sitio estático de este repositorio en GitHub Pages.
