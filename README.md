<div align="center">

<img src="docs/assets/mecabot-logo.svg" alt="MecaBot" width="420">

# MecaBot – Agente mecánico automotriz con razonamiento y herramientas

### Tu mecánico de confianza con IA: escanea el carro, razona qué tiene, compara precios, agenda al taller y recuerda todo.

<a href="docs/assets/mecabot-terminal.svg"><img src="docs/assets/mecabot-terminal.svg" alt="MecaBot en la terminal" width="820"></a>

**Escáner OBD-II · Diagnóstico con semáforo · Precios en 2 tiendas · Compras y citas con confirmación · Memoria del carro**

**[Demo en video](#demo)** · **[Guía rápida](#guía-rápida-de-uso)** · **[Herramientas](#descripción-de-herramientas)** · **[Diagrama de flujo](#diagrama-de-flujo-general)**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Ollama](https://img.shields.io/badge/LLM-Ollama%20qwen2.5%3A7b-000000?style=flat-square&logo=ollama&logoColor=white)
![Claude](https://img.shields.io/badge/opcional-Claude%20API-D97757?style=flat-square&logo=anthropic&logoColor=white)
![Flask](https://img.shields.io/badge/API%20REST-Flask-000000?style=flat-square&logo=flask&logoColor=white)
![eBay](https://img.shields.io/badge/eBay-Browse%20API-E53238?style=flat-square&logo=ebay&logoColor=white)
![SQLite](https://img.shields.io/badge/memoria-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green?style=flat-square)](LICENSE)

</div>

---

## Demo

**Video de demostración:** https://youtu.be/bWTZLmNxDMc

<a href="https://youtu.be/bWTZLmNxDMc"><img src="https://img.youtube.com/vi/bWTZLmNxDMc/hqdefault.jpg" alt="Ver el video de MecaBot en YouTube" width="640"></a>

En el video: diagnóstico con el escáner → ¿puedo seguir manejando? → taller recomendado y cita → precios en RefaccionesMX y eBay → compra con confirmación (y cancelación) → memoria del carro → varios carros en el garaje → dudas del cliente.

---

## Descripción del agente

**MecaBot** es un agente de inteligencia artificial que funciona como un mecánico de confianza. Lee las fallas del carro con un **escáner OBD-II** (simulado), **razona** qué tiene, qué tan grave es y si lo puedes arreglar tú o necesitas un mecánico. Con eso:

- busca y compara **precios de piezas** en dos tiendas (una API REST propia y eBay),
- **compra** la pieza y **agenda cita** con un taller, siempre con tu confirmación,
- te dice si **puedes seguir manejando**,
- revisa el **aceite** (qué tipo usar y dónde comprarlo) y el **mantenimiento** que le toca por kilometraje,
- **recuerda** el carro, las reparaciones, compras y citas en una base de datos.

El cerebro es un LLM (**Ollama** con `qwen2.5:7b`, gratis y local, u opcionalmente **Claude**). El LLM decide en cada paso qué herramienta usar. El código agrega reglas de seguridad para que el modelo no conteste de memoria ni invente datos:

| Mecanismo | Qué hace | Se ve en la terminal como |
|---|---|---|
| Verificador | Si pides precios, un taller, una compra, etc. y el modelo no usó la herramienta, lo obliga a usarla. Si aun así no la usa, el agente la ejecuta directamente | `[verificador]` |
| Doble chequeo | Antes de responder un diagnóstico, revisa que se diagnosticaron todos los códigos, se evaluó la urgencia, se buscaron precios y, si hace falta, un mecánico. Lo que falte, lo completa | `[doble chequeo]` |
| Permisos | Las herramientas que guardan datos o compran solo corren si el usuario lo pidió | `[bloqueado]` |
| Humano en el ciclo | Comprar y agendar siempre piden confirmación `(s/n)` | `[?]` |
| Llamadas a APIs | Cada consulta a una API externa | `[API]` |

### Cómo encaja con el modelo de agente

| Parte del agente | Archivo | Qué es |
|---|---|---|
| Entorno | el carro | Escenarios simulados: `sano`, `falla_encendido`, `mezcla_pobre`, `catalizador`, `electrico`, `sobrecalentamiento`, `transmision`, `frenos_abs`, `sensores_motor` |
| Entradas / sensores | `escaner.py` | Escáner OBD-II: códigos de falla y datos en vivo (RPM, temperatura, voltaje, gasolina) |
| Memoria | `memoria.py` | SQLite (`memoria_carro.db`): garaje con varios carros; cada uno con sus reparaciones, cambios de aceite, compras, citas y conversaciones |
| Razonamiento (LLM) | `cerebro_ollama.py`, `agente.py` | Ollama o Claude, en un ciclo pensar → usar herramienta → observar |
| Herramientas | `herramientas.py`, `datos.py` | 17 herramientas (ver abajo) |
| APIs | `tienda_api.py`, `tiendas.py` | RefaccionesMX (REST propia), eBay, Frankfurter, Ollama |
| Salida | `web.py` + `interfaz/`, o la terminal | Diagnóstico, recomendación, precios, pedidos y citas |

## Descripción de herramientas

| Herramienta | Qué hace |
|---|---|
| `leer_escaner` | Lee los códigos de falla (DTC) y los datos en vivo del carro |
| `diagnosticar_codigo` | Explica un código (**127 en la base**: motor, emisiones, transmisión, frenos ABS, bolsas de aire, híbridos y red): causas, piezas, gravedad, **dificultad** (fácil / media / taller), especialidad y si ya se había reparado. Si el código no está en la base, lo explica por su **familia** (letra = sistema, números = subsistema) |
| `consultar_guia` | Contesta **dudas del cliente** sin escanear: ruidos, humo, olores, fugas, vibraciones, no arranca, se calienta y los **testigos del tablero**. Da causas probables, urgencia y qué hacer |
| `evaluar_urgencia` | Semáforo verde / amarillo / rojo: **¿puedo seguir manejando?** y en qué orden reparar |
| `buscar_precios` | Busca la pieza en **RefaccionesMX** y en **eBay** (precio en pesos con el tipo de cambio) y dice cuál conviene |
| `comprar_pieza` | Hace el pedido en RefaccionesMX (`POST /api/pedidos`) después de que confirmas |
| `buscar_talleres` | Busca mecánicos por especialidad y **recomienda el mejor** por calificación, precio por hora y distancia, con costo estimado de mano de obra y horarios libres |
| `cancelar_compra` / `cancelar_cita` | Cancelan un pedido o una cita por su folio (con confirmación): la pieza regresa al inventario y el horario del taller se libera |
| `agendar_cita` | Agenda con el taller (`POST /api/citas`) después de que confirmas |
| `revisar_aceite` | Aceite recomendado para tu carro, litros, cuándo toca el cambio y dónde comprar aceite y filtro |
| `revisar_mantenimiento` | Servicios que tocan según el kilometraje (frenos, filtro de aire, llantas, banda, etc.) |
| `registrar_vehiculo` | Agrega un carro al garaje (marca, modelo, año y kilometraje) o actualiza sus km |
| `registrar_reparacion` | Guarda una reparación que hiciste (km y costo) |
| `registrar_cambio_aceite` | Guarda un cambio de aceite |
| `ver_historial` | Muestra todo lo que se le ha hecho al carro: reparaciones, aceite, compras y citas |
| `borrar_codigos` | Borra los códigos del escáner después de reparar |

### APIs que usa

| API | Para qué | ¿Claves? |
|---|---|---|
| **Ollama** (`localhost:11434`) | El LLM que razona y elige herramientas | No |
| **RefaccionesMX** (`tienda_api.py`, Flask, `localhost:5050`) | API REST propia: piezas, pedidos, talleres y citas. El agente la arranca solo | No |
| **eBay Browse API** | Precios reales de autopartes con link al producto | Sí, gratis (opcional) |
| **Frankfurter** | Tipo de cambio USD → MXN | No |
| **Claude API** (opcional) | Cerebro alternativo en la nube | Sí |

## Diagrama de flujo general

```mermaid
flowchart TD
    U([Usuario escribe una pregunta]) --> C[Agente agrega el contexto del carro desde la memoria]
    C --> L{LLM razona:<br/>¿necesita una herramienta?}

    L -- Sí --> P{¿Tiene permiso?<br/>compras / guardar datos}
    P -- No --> B[bloqueado] --> L
    P -- Sí --> H[Ejecuta la herramienta]
    H --> S[Escáner OBD-II]
    H --> M[(Memoria SQLite)]
    H --> A[APIs: RefaccionesMX, eBay, Frankfurter]
    H --> Q{¿Compra o cita?}
    Q -- Sí --> CF[Pide confirmación s/n al usuario] --> R
    Q -- No --> R[Resultado de la herramienta]
    S --> R
    M --> R
    A --> R
    R --> L

    L -- No, quiere contestar --> V{Verificador:<br/>¿usó las herramientas que pedía la pregunta?}
    V -- No --> F[Le pide usarla o la ejecuta el agente] --> L
    V -- Sí --> D{Doble chequeo:<br/>¿diagnóstico completo?<br/>códigos, urgencia, precios, taller}
    D -- Falta algo --> F
    D -- Completo --> O([Respuesta: diagnóstico, si puede manejar,<br/>qué arreglar uno mismo, taller y precios])
    O --> U
```

## Guía rápida de uso

### 1. Instalar

Necesitas Python 3.10 o más nuevo y [Ollama](https://ollama.com/download).

```powershell
cd agente_carro
pip install -r requirements.txt
ollama pull qwen2.5:7b
```

### 2. Correr el agente

**Interfaz web (recomendada):** chat, historial de conversaciones y datos del carro en el navegador.

```powershell
python web.py --escenario electrico
```

Se abre sola en http://127.0.0.1:8000. Ahí puedes:

- platicar con MecaBot y ver en vivo los **pasos del agente** (`herramienta`, `API`, `verificador`, `doble chequeo`, `bloqueado`),
- confirmar compras y citas con botones **Sí / No**, y **cancelarlas** desde *Mi carro*,
- ver, retomar o borrar **conversaciones anteriores** (🗑 al pasar el mouse),
- ver **Mi carro**: datos, aceite recomendado, citas, compras, reparaciones y cambios de aceite,
- tener **varios carros** (garaje): arriba eliges con cuál trabajar, o *Registrar otro carro*; cada uno guarda su propio historial,
- cambiar el escenario del escáner sin reiniciar.

<a href="docs/assets/mecabot-web.jpg"><img src="docs/assets/mecabot-web.jpg" alt="Interfaz web de MecaBot" width="820"></a>

**En la terminal:**

```powershell
python agente.py --escenario falla_encendido
```

Escenarios: `sano`, `falla_encendido`, `mezcla_pobre`, `catalizador`, `electrico`, `sobrecalentamiento`, `transmision`, `frenos_abs`, `sensores_motor`. En [`agente_carro/modelos de carros.md`](agente_carro/modelos%20de%20carros.md) hay 5 carros de ejemplo con el escenario que les queda.

Otras opciones:

```powershell
python agente.py --sin-ia --escenario electrico
```

```powershell
python agente.py --modelo claude --escenario electrico
```

`--sin-ia` abre un menú sin LLM. `--modelo claude` necesita la variable `ANTHROPIC_API_KEY`.

### 3. Qué preguntarle

Escribe en el chat de la página (o después de `Tu:` en la terminal):

1. `tengo un Nissan Versa 2018 con 85,000 km, escanea mi carro y dime qué tiene`
2. `si` (cuando ofrezca buscar un taller)
3. `agenda una cita con el taller` → confirma con `s`
4. `¿puedo seguir manejando?`
5. `cómprame las bujías más baratas` → confirma con `s`
6. `ya cambié las bujías a los 85,200 km, me costó 900`
7. `¿qué mantenimiento le toca?`
8. `¿qué le he hecho a mi carro?`

Escribe `salir` para terminar. La memoria se queda guardada para la próxima vez. Para empezar de cero, borra `agente_carro/memoria_carro.db`.

### 4. Activar eBay (opcional)

1. Crea una cuenta en https://developer.ebay.com y un keyset de **Production**.
2. En **Alerts & Notifications**, pide la exención de *Marketplace Account Deletion* ("I do not persist eBay data") para que se active el keyset.
3. En la **misma** ventana de CMD donde vas a correr el agente:

```bat
set EBAY_CLIENT_ID=tu-app-id
set EBAY_CLIENT_SECRET=tu-cert-id
python probar_ebay.py
```

Sin claves el agente funciona igual, solo con RefaccionesMX. Nunca subas tus claves al repositorio.

### 5. Ver la API REST en el navegador

Con el agente abierto, entra a:

- http://127.0.0.1:5050/api/piezas?q=bujias
- http://127.0.0.1:5050/api/talleres?especialidad=electrico
- http://127.0.0.1:5050/api/pedidos
- http://127.0.0.1:5050/api/citas

## Estructura del proyecto

```
agente/
├── README.md
├── LICENSE
├── docs/assets/          # logo y captura de la terminal
└── agente_carro/
    ├── agente.py            # punto de entrada, instrucciones del agente y modo Claude
    ├── cerebro_ollama.py    # ciclo del agente con Ollama, verificador y doble chequeo
    ├── herramientas.py      # las 17 herramientas y sus definiciones (JSON Schema)
    ├── escaner.py           # escáner OBD-II simulado (sensores)
    ├── memoria.py           # memoria en SQLite
    ├── datos.py             # catálogo de piezas, aceites, talleres, mantenimiento
    ├── conocimiento.py      # códigos OBD, familias de códigos y guía de síntomas y testigos
    ├── mas_datos.py         # más códigos, aceite de ~60 modelos, mantenimiento, guía y talleres
    ├── tienda_api.py        # API REST RefaccionesMX (Flask)
    ├── tiendas.py           # clientes de RefaccionesMX, eBay y Frankfurter
    ├── web.py               # interfaz web: chat + historial (Flask, puerto 8000)
    ├── interfaz/            # página de la interfaz (HTML, CSS, JavaScript)
    ├── probar_ebay.py       # prueba rápida de las claves de eBay
    ├── modelos de carros.md # 5 carros de ejemplo
    └── requirements.txt
```

## Pasar a un escáner real

Con un adaptador ELM327 y `pip install obd` se puede crear una clase `EscanerReal` con los mismos métodos que `EscanerSimulado` (`leer_codigos`, `leer_datos_en_vivo`, `borrar_codigos`), sin cambiar el resto del agente.

## Licencia

[MIT](LICENSE) © 2026 Mauro Rodriguez
