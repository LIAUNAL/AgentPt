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

Se adapta a la resolución sin configuración extra:

- **Escritorio (≥1040px):** texto a la izquierda, diagrama a la derecha.
- **Portátil / tablet horizontal:** mismo layout con tipografía reducida.
- **Tablet vertical y móvil:** una sola columna (texto arriba, diagrama abajo) con scroll dentro del slide.
- **Móvil (≤560px):** los botones pasan a flechas, se oculta el running title y los logos se reducen.
- **Móvil horizontal (alto ≤520px):** modo compacto para no perder el cuerpo del slide.
- **Pantallas ≥1900px:** tipografía ampliada para proyección en sala.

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
