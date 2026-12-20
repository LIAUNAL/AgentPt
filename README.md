# Agentes de <abbr title="Inteligencia Artificial">IA</abbr> en el ciclo de vida del desarrollo de software

Deck de propuesta y entendimiento sobre la implementación de agentes de <abbr title="Inteligencia Artificial">IA</abbr> en el ciclo de vida del desarrollo de software (<abbr title="Software Development Life Cycle (ciclo de vida del desarrollo de software)">Software Development Life Cycle (SDLC)</abbr>), del Laboratorio de Inteligencia Artificial de la Universidad Nacional de Colombia sede Manizales.

**Presentación en vivo: https://liaunal.github.io/AgentPt/**

## Qué es

Un <abbr title="HyperText Markup Language (lenguaje de marcado de hipertexto)">HTML</abbr> independiente (<abbr title="HyperText Markup Language (lenguaje de marcado de hipertexto)">HTML</abbr> + <abbr title="Cascading Style Sheets (hojas de estilo en cascada)">CSS</abbr> + <abbr title="JavaScript (lenguaje de programación del navegador)">JS</abbr>, sin build ni dependencias), construido de forma incremental, que desarrolla la propuesta de adopción de agentes en el <abbr title="Software Development Life Cycle (ciclo de vida del desarrollo de software)">SDLC</abbr>: motivación, evidencia con métricas citadas, riesgos y la respuesta metodológica, hasta el stack <abbr title="Stack de especificaciones del deck que teje cada etapa del ciclo con su herramienta ('SPEC' = especificaciones, 'WEAVER' = tejedor)">UN-SpecWeaver</abbr>. 70 slides organizados en 6 módulos (portada + 69 diapositivas).

## Contenido

| # | Módulo | Tema |
|---|--------|------|
| 1 | Antes de la <abbr title="Inteligencia Artificial">IA</abbr> | El ciclo de vida tradicional y una diapositiva por rol: producto, UX/UI, arquitectura, desarrollo, datos, <abbr title="Quality Assurance (aseguramiento de la calidad)">QA</abbr>, seguridad, DevOps/<abbr title="Site Reliability Engineering (ingeniería de confiabilidad del sitio)">SRE</abbr> y liderazgo, con sus entregables y sus handoffs |
| 2 | La <abbr title="Inteligencia Artificial">IA</abbr> reconfigura los roles | Del ciclo de fases a bucles, veredicto sobre el empleo, la puerta de entrada de los juniors, roles que nacen, se encogen o se fusionan, mapa de los nueve roles antes y ahora, reparto <abbr title="Inteligencia Artificial">IA</abbr>/humano y el caso de Colombia y América Latina |
| 3 | Los agentes de código | Diferencia chat/agente, anatomía y estándares abiertos (AGENTS.md, Agent Skills, <abbr title="Model Context Protocol (protocolo de contexto de modelos)">MCP</abbr>), una ficha por agente (Claude Code, Codex, Antigravity, OpenCode y Pi), los demás y el mercado: adopción, precios y lo que mide cada benchmark |
| 4 | Evidencia | Estadísticas citadas de productividad y adopción, matices de contexto, efecto amplificador de la <abbr title="Inteligencia Artificial">IA</abbr> y riesgos consolidados |
| 5 | La respuesta | Contexto amplio necesario, ingeniería aplicada a la <abbr title="Inteligencia Artificial">IA</abbr>, ecosistema de piezas y vínculo requisitos→código, con capturas reales del flujo brief→<abbr title="Product Requirements Document (documento de requisitos de producto)">Product Requirements Document (PRD)</abbr>→épicas→memoria |
| 6 | <abbr title="Stack de especificaciones del deck que teje cada etapa del ciclo con su herramienta ('SPEC' = especificaciones, 'WEAVER' = tejedor)">UN-SpecWeaver</abbr> | El stack: qué herramientas ya se conectan y cuáles están en roadmap, más un tutorial práctico con el <abbr title="Command-Line Interface (interfaz de línea de comandos)">CLI</abbr> y comandos "/" reales, qué agente de código puede alojarlo, capturas del dashboard y el video completo del caso Sistema de Créditos y Becas |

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
- **Móvil (≤560 px):** tipografía, logos y botones más pequeños; los diagramas conservan una escala legible y se deslizan de lado dentro de su tarjeta (ese gesto no cambia de diapositiva).
- **Móvil horizontal (alto ≤520 px):** modo compacto para no perder el cuerpo del slide.
- **Portada:** si no cabe en la pantalla se desplaza hacia abajo; nunca recorta el título.

En escritorio el tamaño del texto lo fija la ventana: el zoom del navegador no lo agranda mientras el deck quepa (hasta unos 1080 × 675 px equivalentes); por debajo, el texto deja de encoger y vuelve el scroll.

## Exportar a PDF

Con el deck abierto, imprime la página (`Ctrl+P` o `Cmd+P`) y elige «Guardar como PDF»: salen todas las diapositivas, una por página en 16:9, sin la barra de módulos ni el pie. En papel, cada diapositiva se ajusta a una hoja apaisada.

El video queda como imagen fija, con el enlace para verlo en la web. Probado en Chrome.

## Ejecutar localmente

No requiere instalación ni build. Cualquier servidor estático sirve:

```bash
git clone https://github.com/LIAUNAL/AgentPt.git
cd AgentPt
python3 -m http.server 8000
```

Abre http://localhost:8000/.

## Editar el deck

Todo el contenido está en `index.html`: cada diapositiva es un `<article class="slide">`. Al cambiarlo:

- **Numeración.** Al añadir, quitar o mover una diapositiva hay que renumerar los `data-index` (empiezan en 0), el número del rótulo de cada una (`slide-kicker`), el total del contador y los `data-first` de la barra de módulos.
- **Tamaño.** Cada diapositiva debe caber sin scroll en una ventana de 1440 × 900. Si el texto no cabe, antes de recortarlo prueba `is-dense` (lista con letra algo menor) o `is-text-wide` (columna de texto más ancha). Las diapositivas sin figura llevan `is-wide`, y las que necesitan una figura grande, `is-figure-wide`.
- **Citas.** Cada cita `(Autor, año)` necesita su entrada en las diapositivas de Fuentes, que van en orden alfabético, y cada fuente debe estar citada en alguna diapositiva. Una fuente de dos autores se cita con los dos apellidos, `(Pérez & García, 2024)`; una de tres o más, con el primero y «et al.».
- **Imágenes.** Cada `<img>` lleva `alt` (vacío, `alt=""`, solo si es decorativa) y el `width` y `height` reales del archivo.
- **Caché.** Si cambias `styles.css` o `app.js`, cambia también el `?v=` con el que `index.html` los enlaza; si no, quien ya abrió el deck sigue viendo la versión anterior.

### Comprobar los cambios

```bash
python3 scripts/check_deck.py
```

Revisa todo lo anterior y, además, que no queden etiquetas sin cerrar, que los archivos enlazados existan y que cada diapositiva quepa en 1440 × 900, 1280 × 720 y 1920 × 1080. Solo necesita Python 3. Para medir las diapositivas usa Chrome, Chromium o Edge, y para la sintaxis de `app.js`, Node.js: si falta alguno, omite esa comprobación y lo avisa.

Con `--base origin/main` comprueba también que el `?v=` cambió si lo hicieron el <abbr title="Cascading Style Sheets (hojas de estilo en cascada)">CSS</abbr> o el <abbr title="JavaScript (lenguaje de programación del navegador)">JS</abbr>.

## Estructura

```
index.html             # Deck de la propuesta (70 slides, 6 módulos)
assets/css/styles.css  # Estilos y tema visual
assets/js/app.js       # Navegación, teclado, gestos táctiles y contador
assets/fonts/          # Tipografías, servidas desde el propio sitio
assets/images/         # Logos, iconos y capturas usadas en las diapositivas
assets/videos/         # Video del caso Sistema de Créditos y Becas
scripts/check_deck.py  # Comprobación automática del deck
demos/                 # Guías de ejercicios prácticos con agentes
odd/                   # Notas de planificación de cambios del deck
.github/workflows/     # Despliegue a GitHub Pages y comprobaciones
```

## Despliegue

Cada push a `main` dispara el workflow [`pages.yml`](.github/workflows/pages.yml), que publica el sitio estático de este repositorio en GitHub Pages.

En paralelo, [`checks.yml`](.github/workflows/checks.yml) ejecuta la comprobación del deck con cada cambio en `main` y en cada pull request. Va aparte del despliegue: si falla, el commit queda marcado en rojo, pero el sitio se publica igual.
