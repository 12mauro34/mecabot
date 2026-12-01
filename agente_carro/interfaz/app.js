// Interfaz de MecaBot: chat con el agente + historial del carro.
// Habla con web.py por medio de su API (fetch a /api/...).

const $ = (selector) => document.querySelector(selector);
const mensajes = $("#mensajes");
const entrada = $("#entrada");
const botonEnviar = $("#enviar");

let desde = 0;              // cuantos eventos del turno actual ya se mostraron
let consultando = false;    // si ya hay un ciclo pidiendo eventos
let vivo = null;            // burbuja de "MecaBot esta pensando" del turno actual
let confirmacionesTurno = [];

// ---------------------------------------------------------------- utilidades
async function api(ruta, opciones = {}) {
  const respuesta = await fetch(ruta, {
    headers: { "Content-Type": "application/json" },
    ...opciones,
    body: opciones.body ? JSON.stringify(opciones.body) : undefined,
  });
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) throw new Error(datos.error || `Error ${respuesta.status}`);
  return datos;
}

function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

function markdown(texto) {
  if (window.marked && window.DOMPurify) {
    return DOMPurify.sanitize(marked.parse(texto || "", { breaks: true }));
  }
  return escapar(texto).replace(/\n/g, "<br>"); // sin internet: texto simple
}

function dinero(valor) {
  return `$${Number(valor || 0).toLocaleString("es-MX")} MXN`;
}

function fechaBonita(iso) {
  if (!iso) return "";
  const fecha = new Date(iso.length <= 10 ? `${iso}T12:00` : iso);
  if (isNaN(fecha)) return iso;
  return fecha.toLocaleString("es-MX", {
    day: "numeric", month: "short",
    ...(iso.length > 10 ? { hour: "2-digit", minute: "2-digit" } : {}),
  });
}

function bajarAlFinal() {
  mensajes.scrollTop = mensajes.scrollHeight;
}

if (window.DOMPurify) {
  // los links (eBay) se abren en otra pestana
  DOMPurify.addHook("afterSanitizeAttributes", (nodo) => {
    if (nodo.tagName === "A") {
      nodo.setAttribute("target", "_blank");
      nodo.setAttribute("rel", "noopener noreferrer");
    }
  });
}

// ---------------------------------------------------------------- mensajes
function quitarBienvenida() {
  $("#bienvenida")?.remove();
}

// Tarjetas de precios con los datos reales de las APIs (no dependen de lo que escriba el modelo)
function htmlOfertas(pasos) {
  const grupos = (pasos || []).filter((p) => p.tipo === "ofertas");
  return grupos.map(({ datos }) => {
    const locales = (datos.locales || []).map((o, i) => `
      <li class="oferta">
        <div class="oferta-info">
          <div class="oferta-titulo">${escapar(o.marca)}${i === 0 ? ` <span class="insignia">Más barata</span>` : ""}</div>
          <div class="oferta-meta">${escapar(o.vendedor)}${o.envio ? ` · ${escapar(o.envio)}` : ""}</div>
        </div>
        <div class="oferta-precio">${dinero(o.precio_mxn)}</div>
        <button class="boton-oferta comprar" data-pieza="${escapar(datos.pieza)}" data-tienda="${escapar(o.vendedor)}">Comprar</button>
      </li>`).join("");
    const ebay = (datos.ebay || []).filter((e) => /^https:\/\/([a-z]+\.)?ebay\.com\//.test(e.url || "")).map((e) => `
      <li class="oferta">
        <div class="oferta-info">
          <div class="oferta-titulo">${escapar(e.titulo)}</div>
          <div class="oferta-meta">eBay${e.condicion ? ` · ${escapar(e.condicion)}` : ""} · US$${escapar(e.precio_usd)}</div>
        </div>
        <div class="oferta-precio">${e.precio_mxn_aprox ? `~${dinero(e.precio_mxn_aprox)}` : `US$${escapar(e.precio_usd)}`}</div>
        <a class="boton-oferta ebay" href="${escapar(e.url)}" target="_blank" rel="noopener noreferrer">Ver en eBay ↗</a>
      </li>`).join("");
    return `
      <div class="ofertas">
        <div class="ofertas-titulo">💲 Precios: ${escapar(datos.pieza)}</div>
        ${locales ? `<div class="ofertas-tienda">RefaccionesMX</div><ul>${locales}</ul>` : ""}
        ${ebay ? `<div class="ofertas-tienda">eBay (EE.UU.)</div><ul>${ebay}</ul>
                  <div class="ofertas-nota">Precios de eBay sin envío ni impuestos de importación.</div>`
               : datos.nota_ebay ? `<div class="ofertas-nota">${escapar(datos.nota_ebay)}</div>` : ""}
      </div>`;
  }).join("");
}

function htmlPasos(pasos, abierto = false) {
  pasos = (pasos || []).filter((p) => p.tipo !== "ofertas");
  if (!pasos.length) return "";
  const items = pasos.map((p) => {
    const clase = p.tipo.replace(/\s+/g, "-");
    return `<li class="paso"><span class="etiqueta ${escapar(clase)}">${escapar(p.tipo)}</span>
            <span class="paso-texto">${escapar(p.texto)}</span></li>`;
  }).join("");
  return `<details class="pasos"${abierto ? " open" : ""}>
            <summary>Pasos del agente (${pasos.length})</summary><ol>${items}</ol></details>`;
}

function agregarUsuario(texto, fecha) {
  quitarBienvenida();
  const div = document.createElement("div");
  div.className = "mensaje usuario";
  div.innerHTML = `<div class="burbuja">${escapar(texto)}
    ${fecha ? `<div class="fecha-mensaje">${fechaBonita(fecha)}</div>` : ""}</div>`;
  mensajes.appendChild(div);
  bajarAlFinal();
}

function agregarMecabot(texto, pasos, fecha) {
  quitarBienvenida();
  const div = document.createElement("div");
  div.className = "mensaje mecabot";
  div.innerHTML = `<div class="avatar">🔧</div>
    <div class="burbuja">${markdown(texto)}${htmlOfertas(pasos)}${htmlPasos(pasos)}
    ${fecha ? `<div class="fecha-mensaje">${fechaBonita(fecha)}</div>` : ""}</div>`;
  mensajes.appendChild(div);
  bajarAlFinal();
  return div;
}

function limpiarChat() {
  mensajes.innerHTML = "";
}

function mostrarBienvenida() {
  limpiarChat();
  mensajes.innerHTML = `
    <div id="bienvenida" class="bienvenida">
      <h1>¿Qué le pasa a tu carro?</h1>
      <p>MecaBot lee el escáner, razona qué tiene, compara precios, agenda al taller y recuerda todo.</p>
      <div class="sugerencias">
        <button>tengo un Nissan Versa 2018 con 85,000 km, escanea mi carro y dime qué tiene</button>
        <button>¿puedo seguir manejando?</button>
        <button>cómprame las bujías más baratas</button>
        <button>¿qué mantenimiento le toca?</button>
        <button>¿qué le he hecho a mi carro?</button>
      </div>
    </div>`;
}

// ---------------------------------------------------------------- turno en vivo
function crearBurbujaViva() {
  quitarBienvenida();
  const div = document.createElement("div");
  div.className = "mensaje mecabot pensando";
  div.innerHTML = `<div class="avatar">🔧</div>
    <div class="burbuja">
      <div><strong>MecaBot está pensando</strong><span class="puntos"><i></i><i></i><i></i></span></div>
      <div class="pasos"><ol></ol></div>
      <div class="zona-confirmacion"></div>
    </div>`;
  mensajes.appendChild(div);
  bajarAlFinal();
  return div;
}

function agregarPasoVivo(tipo, texto) {
  const lista = vivo.querySelector(".pasos ol");
  const li = document.createElement("li");
  li.className = "paso";
  li.innerHTML = `<span class="etiqueta ${escapar(tipo.replace(/\s+/g, "-"))}">${escapar(tipo)}</span>
                  <span class="paso-texto">${escapar(texto)}</span>`;
  lista.appendChild(li);
  bajarAlFinal();
}

function mostrarConfirmacion(evento) {
  const zona = vivo.querySelector(".zona-confirmacion");
  zona.innerHTML = `
    <div class="confirmacion">
      <strong>${escapar(evento.texto)}</strong>
      <div class="detalle">${escapar(evento.detalle || "")}</div>
      <div class="botones">
        <button class="si">Sí, confirmar</button>
        <button class="no">No</button>
      </div>
    </div>`;
  const responder = async (acepto) => {
    zona.querySelectorAll("button").forEach((b) => (b.disabled = true));
    try {
      await api("/api/confirmar", { method: "POST", body: { acepto } });
    } catch (e) {
      zona.insertAdjacentHTML("beforeend", `<div class="aviso-error">${escapar(e.message)}</div>`);
    }
  };
  zona.querySelector(".si").onclick = () => responder(true);
  zona.querySelector(".no").onclick = () => responder(false);
  bajarAlFinal();
}

function resolverConfirmacion(evento) {
  const aceptado = evento.tipo === "confirmado";
  const zona = vivo.querySelector(".zona-confirmacion");
  zona.innerHTML = `<div class="resultado-confirmacion ${aceptado ? "si" : "no"}">
    ${aceptado ? "✔ Confirmado" : "✖ Cancelado"}: ${escapar(evento.texto)}</div>`;
  confirmacionesTurno.push({ tipo: aceptado ? "confirmado" : "cancelado", texto: evento.texto });
}

function terminarTurno(evento) {
  const pasos = [...(evento.pasos || []), ...confirmacionesTurno.map((c) => ({ tipo: c.tipo, texto: c.texto }))];
  vivo.remove();
  vivo = null;
  if (evento.tipo === "error") {
    const div = agregarMecabot("", []);
    div.querySelector(".burbuja").innerHTML = `<span class="aviso-error">${escapar(evento.texto)}</span>`;
  } else {
    agregarMecabot(evento.texto, pasos, new Date().toISOString());
  }
}

async function seguirTurno() {
  if (consultando) return;
  consultando = true;
  bloquear(true);
  try {
    while (true) {
      const datos = await api(`/api/eventos?desde=${desde}`);
      for (const evento of datos.eventos) {
        desde += 1;
        if (!vivo) vivo = crearBurbujaViva();
        if (evento.tipo === "paso") agregarPasoVivo(evento.etiqueta, evento.texto);
        else if (evento.tipo === "confirmacion") mostrarConfirmacion(evento);
        else if (evento.tipo === "confirmado" || evento.tipo === "cancelado") resolverConfirmacion(evento);
        else if (evento.tipo === "respuesta" || evento.tipo === "error") terminarTurno(evento);
      }
      if (!datos.ocupado && !datos.eventos.length) break;
      await new Promise((r) => setTimeout(r, 500));
    }
  } catch (e) {
    agregarMecabot(`⚠️ Se perdió la conexión con MecaBot: ${e.message}`, []);
  } finally {
    consultando = false;
    bloquear(false);
    if (vivo) { vivo.remove(); vivo = null; }
    cargarHistorial();
    cargarConversaciones();
  }
}

function bloquear(si) {
  botonEnviar.disabled = si;
  entrada.placeholder = si ? "MecaBot está trabajando…" : "Escribe tu pregunta…";
}

async function enviar(texto) {
  texto = texto.trim();
  if (!texto || consultando) return;
  entrada.value = "";
  ajustarAltura();
  mostrarPanel("chat");
  agregarUsuario(texto, new Date().toISOString());
  try {
    await api("/api/mensaje", { method: "POST", body: { texto } });
  } catch (e) {
    agregarMecabot(`⚠️ ${e.message}`, []);
    return;
  }
  desde = 0;
  confirmacionesTurno = [];
  vivo = crearBurbujaViva();
  seguirTurno();
}

// ---------------------------------------------------------------- conversaciones
async function cargarConversaciones() {
  const { conversaciones, actual } = await api("/api/conversaciones");
  const lista = $("#lista-conversaciones");
  if (!conversaciones.length) {
    lista.innerHTML = `<li class="conv-meta">Todavía no hay conversaciones.</li>`;
    return actual;
  }
  lista.innerHTML = conversaciones.map((c) => `
    <li class="conv"><button class="borrar-conv" data-borrar="${c.id}" title="Borrar conversación"
        aria-label="Borrar conversación">🗑</button>
      <button data-id="${c.id}" class="${c.id === actual ? "actual" : ""}">
      <span class="conv-titulo">${escapar(c.titulo)}</span>
      <span class="conv-meta">${c.carro ? `🚗 ${escapar(c.carro)} · ` : ""}${fechaBonita(c.fecha)} · ${c.mensajes} mensajes</span>
    </button></li>`).join("");
  lista.querySelectorAll("button[data-id]").forEach((b) => (b.onclick = () => abrirConversacion(Number(b.dataset.id))));
  lista.querySelectorAll("button[data-borrar]").forEach((b) => (b.onclick = () => borrarConversacion(Number(b.dataset.borrar))));
  return actual;
}

async function borrarConversacion(id) {
  if (consultando) return alert("Espera a que MecaBot termine");
  if (!confirm("¿Borrar esta conversación? No se puede deshacer.\n(Las compras, citas y reparaciones del carro se quedan.)")) return;
  try {
    const { era_la_actual } = await api(`/api/conversaciones/${id}`, { method: "DELETE" });
    if (era_la_actual) mostrarBienvenida();
    cargarConversaciones();
  } catch (e) {
    alert(e.message);
  }
}

function pintarConversacion(lista) {
  limpiarChat();
  if (!lista.length) return mostrarBienvenida();
  for (const m of lista) {
    if (m.rol === "usuario") agregarUsuario(m.texto, m.fecha);
    else agregarMecabot(m.texto, m.pasos, m.fecha);
  }
}

async function abrirConversacion(id) {
  if (consultando) return;
  try {
    const { mensajes: lista } = await api(`/api/conversaciones/${id}/abrir`, { method: "POST" });
    pintarConversacion(lista);
    mostrarPanel("chat");
    cargarConversaciones();
    cargarHistorial();  // la conversacion puede ser de otro carro del garaje
  } catch (e) {
    alert(e.message);
  }
}

$("#nueva").onclick = async () => {
  if (consultando) return;
  await api("/api/conversaciones/nueva", { method: "POST" });
  mostrarBienvenida();
  mostrarPanel("chat");
  cargarConversaciones();
  entrada.focus();
};

// ---------------------------------------------------------------- historial del carro
function lista(selector, elementos, vacio, pintar) {
  const ul = $(selector);
  ul.innerHTML = elementos.length
    ? elementos.slice().reverse().map(pintar).join("")
    : `<li class="vacio">${vacio}</li>`;
}

let totalesPrevios = null;

async function cargarHistorial() {
  const h = await api("/api/historial");

  const tarjeta = $("#tarjeta-carro");
  if (h.vehiculo) {
    const v = h.vehiculo;
    tarjeta.className = "tarjeta-carro";
    tarjeta.innerHTML = `
      <div class="nombre">${escapar(v.marca)} ${escapar(v.modelo)} ${v.anio}</div>
      <div class="km">${Number(v.km).toLocaleString("es-MX")} km</div>
      ${h.aceite_recomendado ? `<div class="aceite">Aceite: ${escapar(h.aceite_recomendado.tipo)} ·
        ${h.aceite_recomendado.litros} L · cada ${Number(h.aceite_recomendado.cada_km).toLocaleString("es-MX")} km</div>` : ""}`;
  } else {
    tarjeta.className = "tarjeta-carro vacia";
    tarjeta.innerHTML = `<div class="nombre">Sin carro registrado</div>
      <div class="km">Dile a MecaBot qué carro tienes, por ejemplo: "tengo un Nissan Versa 2018 con 85,000 km".</div>`;
  }

  const cancelada = (x) => x.estado === "cancelada";
  const botonCancelar = (tipo, x) => !cancelada(x) && x.folio
    ? `<button class="cancelar" data-tipo="${tipo}" data-folio="${x.folio}">Cancelar</button>` : "";
  const insignia = (x) => cancelada(x) ? ` <span class="insignia-cancelada">Cancelada</span>` : "";
  lista("#lista-citas", h.citas, "Sin citas", (c) => `
    <li class="${cancelada(c) ? "es-cancelada" : ""}"><div class="titulo">${escapar(c.taller)}${insignia(c)}</div>
    <div class="meta">${escapar(c.fecha_hora)} · folio ${c.folio} · ☎ ${escapar(c.telefono)}</div>
    <div class="meta">${escapar(c.motivo)}</div>${botonCancelar("cita", c)}</li>`);
  lista("#lista-compras", h.compras, "Sin compras", (c) => `
    <li class="${cancelada(c) ? "es-cancelada" : ""}"><div class="titulo">${escapar(c.pieza)} · ${dinero(c.precio)}${insignia(c)}</div>
    <div class="meta">${escapar(c.marca)} · ${escapar(c.tienda)} · ${fechaBonita(c.fecha)}${c.folio ? ` · folio ${c.folio}` : ""}</div>
    ${botonCancelar("compra", c)}</li>`);
  lista("#lista-reparaciones", h.reparaciones, "Sin reparaciones", (r) => `
    <li><div class="titulo">${escapar(r.descripcion)}</div>
    <div class="meta">${Number(r.km).toLocaleString("es-MX")} km · ${dinero(r.costo)}${r.codigo ? ` · ${escapar(r.codigo)}` : ""}
    · ${fechaBonita(r.fecha)}</div></li>`);
  lista("#lista-aceite", h.cambios_aceite, "Sin cambios registrados", (a) => `
    <li><div class="titulo">${escapar(a.tipo_aceite)}</div>
    <div class="meta">${Number(a.km).toLocaleString("es-MX")} km · ${fechaBonita(a.fecha)}</div></li>`);

  // resalta lo que se acaba de agregar
  const totales = { "#lista-citas": h.citas.length, "#lista-compras": h.compras.length,
                    "#lista-reparaciones": h.reparaciones.length, "#lista-aceite": h.cambios_aceite.length };
  if (totalesPrevios) {
    for (const [sel, n] of Object.entries(totales)) {
      if (n > totalesPrevios[sel]) $(`${sel} li`)?.classList.add("nuevo");
    }
  }
  totalesPrevios = totales;

  // Garaje: selector de carro (o "registrar otro")
  const carro = $("#carro");
  carro.innerHTML = h.vehiculos.map((v) =>
    `<option value="${v.id}">${escapar(v.marca)} ${escapar(v.modelo)} ${v.anio}</option>`).join("")
    + `<option value="">➕ Registrar otro carro</option>`;
  carro.value = h.vehiculo ? String(h.vehiculo.id) : "";

  const select = $("#escenario");
  if (!select.options.length) {
    select.innerHTML = h.escenarios.map((e) => `<option value="${e}">${e.replace("_", " ")}</option>`).join("");
  }
  select.value = h.escenario;
  const ebay = $("#pastilla-ebay");
  ebay.textContent = h.ebay ? "eBay conectado" : "eBay sin claves";
  ebay.className = `pastilla ${h.ebay ? "ok" : "no"}`;
  const modelo = $("#pastilla-modelo");
  modelo.textContent = `Ollama · ${h.modelo}`;
  modelo.className = "pastilla ok";
}

// Botones "Cancelar" de citas y compras (panel Mi carro)
$("#panel-carro").addEventListener("click", async (e) => {
  const boton = e.target.closest("button.cancelar");
  if (!boton) return;
  if (consultando) return alert("Espera a que MecaBot termine");
  const { tipo, folio } = boton.dataset;
  const que = tipo === "cita" ? "la cita" : "la compra";
  if (!confirm(`¿Cancelar ${que} con folio ${folio}?`)) return;
  boton.disabled = true;
  try {
    const r = await api("/api/cancelar", { method: "POST", body: { tipo, folio: Number(folio) } });
    if (r.nota) alert(r.nota);
  } catch (error) {
    alert(error.message);
  }
  cargarHistorial();
});

$("#carro").onchange = async (e) => {
  if (consultando) {
    alert("Espera a que MecaBot termine");
    return cargarHistorial();
  }
  try {
    await api("/api/vehiculo", { method: "POST", body: { id: e.target.value || null } });
  } catch (error) {
    alert(error.message);
  }
  // otro carro = conversacion nueva, para no mezclar los datos de los carros
  mostrarBienvenida();
  if (!e.target.value) {
    entrada.value = "tengo un ";
    entrada.focus();
  }
  mostrarPanel("chat");
  cargarHistorial();
  cargarConversaciones();
};

$("#escenario").onchange = async (e) => {
  try {
    await api("/api/escenario", { method: "POST", body: { escenario: e.target.value } });
  } catch (error) {
    alert(error.message);
    cargarHistorial();
  }
};

// ---------------------------------------------------------------- pestanas (celular)
function mostrarPanel(nombre) {
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("activo", p.id === `panel-${nombre}`));
  document.querySelectorAll(".pestanas button").forEach((b) => b.classList.toggle("activa", b.dataset.panel === nombre));
}
document.querySelectorAll(".pestanas button").forEach((b) => (b.onclick = () => mostrarPanel(b.dataset.panel)));

// ---------------------------------------------------------------- formulario
function ajustarAltura() {
  entrada.style.height = "auto";
  entrada.style.height = `${Math.min(entrada.scrollHeight, 160)}px`;
  entrada.style.overflowY = entrada.scrollHeight > 160 ? "auto" : "hidden";
}
entrada.addEventListener("input", ajustarAltura);
entrada.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    enviar(entrada.value);
  }
});
$("#formulario").addEventListener("submit", (e) => {
  e.preventDefault();
  enviar(entrada.value);
});
mensajes.addEventListener("click", (e) => {
  if (e.target.matches(".sugerencias button")) enviar(e.target.textContent);
  // "Comprar" en una tarjeta: se lo pide al agente, que igual pide confirmar con Si / No
  if (e.target.matches(".boton-oferta.comprar")) {
    enviar(`cómprame ${e.target.dataset.pieza} en ${e.target.dataset.tienda}`);
  }
});

// ---------------------------------------------------------------- inicio
(async function iniciar() {
  try {
    await cargarHistorial();
    const actual = await cargarConversaciones();
    if (actual) {
      const { mensajes: guardados } = await api(`/api/conversaciones/${actual}`);
      pintarConversacion(guardados);
    }
    const estado = await api("/api/eventos?desde=0");
    if (estado.ocupado) {   // se recargo la pagina a media respuesta
      desde = 0;
      vivo = crearBurbujaViva();
      seguirTurno();
    }
  } catch (e) {
    agregarMecabot(`⚠️ No me pude conectar con el servidor: ${e.message}`, []);
  }
  entrada.focus();
})();
