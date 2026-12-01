"""
CONOCIMIENTO del mecanico: mas codigos OBD-II, como leer un codigo desconocido y una
guia de sintomas y testigos del tablero para contestar dudas del cliente.

datos.py junta todo esto con lo demas (CODIGOS_OBD, REPARACION, CATALOGO).

Significado de los codigos genericos segun el estandar SAE J2012. Las causas, horas de
mano de obra y precios son aproximados (orientativos), no sustituyen al manual del carro.
"""

# ---------------------------------------------------------------------------
# Codigos OBD-II extra.
#   d = descripcion, g = gravedad, c = causas, p = piezas
#   r = (dificultad, especialidad, horas_mano_obra, urgencia, nota)
# ---------------------------------------------------------------------------
_CODIGOS = {
    # ---- Aire, combustible y sensores del motor (P00xx - P02xx) ----
    "P0011": dict(d="Arbol de levas A demasiado adelantado (banco 1): falla en la sincronizacion variable (VVT)",
                  g="media", c=["Aceite bajo o sucio", "Solenoide VVT pegado", "Cadena de distribucion estirada"],
                  p=["solenoide VVT", "aceite de motor"],
                  r=("taller", "motor", 2.0, "amarillo",
                     "Primero revisa nivel y calidad del aceite; si sigue, el solenoide o la cadena van al taller.")),
    "P0016": dict(d="El ciguenal y el arbol de levas no estan sincronizados (banco 1)",
                  g="alta", c=["Cadena o banda de distribucion brincada o estirada", "Sensor de arbol de levas",
                               "Sensor de ciguenal"],
                  p=["sensor de arbol de levas", "sensor de ciguenal"],
                  r=("taller", "motor", 3.0, "rojo",
                     "Si la distribucion se brinco, el motor se puede danar gravemente. No lo fuerces.")),
    "P0087": dict(d="Presion del riel de gasolina demasiado baja",
                  g="alta", c=["Bomba de gasolina debil", "Filtro de gasolina tapado", "Regulador de presion"],
                  p=["bomba de gasolina", "filtro de gasolina"],
                  r=("taller", "motor", 2.0, "amarillo",
                     "El carro puede perder fuerza o apagarse; conviene medir la presion de gasolina.")),
    "P0100": dict(d="Falla en el circuito del sensor de flujo de aire (MAF)",
                  g="media", c=["Conector o cable del MAF danado", "Sensor MAF descompuesto"],
                  p=["sensor MAF"],
                  r=("media", "motor", 0.5, "amarillo", "Revisa el conector; el MAF se cambia con desarmador.")),
    "P0101": dict(d="Lectura del sensor de flujo de aire (MAF) fuera de rango",
                  g="media", c=["Sensor MAF sucio", "Filtro de aire tapado", "Fuga de aire despues del MAF"],
                  p=["sensor MAF", "filtro de aire"],
                  r=("facil", "motor", 0.5, "amarillo",
                     "Limpia el MAF con limpiador especial (no lo toques) y cambia el filtro de aire.")),
    "P0102": dict(d="Senal baja del sensor de flujo de aire (MAF)",
                  g="media", c=["Conector flojo", "Cable roto", "Sensor MAF danado"],
                  p=["sensor MAF"],
                  r=("media", "motor", 0.5, "amarillo", "Revisa conector y cables antes de cambiar el sensor.")),
    "P0106": dict(d="Sensor de presion del multiple (MAP) fuera de rango",
                  g="media", c=["Manguera de vacio del MAP rota", "Sensor MAP sucio o danado"],
                  p=["sensor MAP"],
                  r=("media", "motor", 0.5, "amarillo", "Revisa la manguerita de vacio del sensor; es barata.")),
    "P0113": dict(d="Senal alta del sensor de temperatura del aire de admision (IAT)",
                  g="baja", c=["Sensor IAT desconectado", "Cable abierto", "Sensor IAT danado"],
                  p=["sensor de temperatura de aire"],
                  r=("facil", "motor", 0.3, "verde", "Casi siempre es el conector; el sensor es barato.")),
    "P0116": dict(d="Sensor de temperatura del motor (ECT) fuera de rango",
                  g="media", c=["Sensor de temperatura danado", "Termostato pegado", "Anticongelante bajo"],
                  p=["sensor de temperatura del motor", "termostato"],
                  r=("media", "enfriamiento", 0.8, "amarillo", "Revisa el anticongelante antes de cambiar piezas.")),
    "P0117": dict(d="Senal baja del sensor de temperatura del motor (ECT)",
                  g="media", c=["Sensor en corto", "Cable aterrizado"],
                  p=["sensor de temperatura del motor"],
                  r=("media", "enfriamiento", 0.8, "amarillo",
                     "El ventilador puede quedarse prendido y el carro gastar mas gasolina.")),
    "P0118": dict(d="Senal alta del sensor de temperatura del motor (ECT)",
                  g="media", c=["Sensor desconectado o danado", "Cable abierto"],
                  p=["sensor de temperatura del motor"],
                  r=("media", "enfriamiento", 0.8, "amarillo",
                     "La computadora no sabe la temperatura real: vigila el reloj de temperatura.")),
    "P0121": dict(d="Sensor de posicion del acelerador (TPS) fuera de rango",
                  g="media", c=["TPS desgastado", "Cuerpo de aceleracion sucio"],
                  p=["sensor TPS", "cuerpo de aceleracion"],
                  r=("media", "motor", 1.0, "amarillo", "Puede dar jaloneos o acelerar raro.")),
    "P0122": dict(d="Senal baja del sensor de posicion del acelerador (TPS)",
                  g="media", c=["TPS danado", "Conector flojo"],
                  p=["sensor TPS"],
                  r=("media", "motor", 1.0, "amarillo", "El carro puede entrar en 'modo seguro' con poca fuerza.")),
    "P0125": dict(d="El motor no calienta lo suficiente para el control de combustible",
                  g="baja", c=["Termostato abierto", "Anticongelante bajo", "Sensor de temperatura"],
                  p=["termostato", "anticongelante"],
                  r=("media", "enfriamiento", 1.0, "verde", "Gasta mas gasolina y la calefaccion calienta poco.")),
    "P0130": dict(d="Falla en el circuito del sensor de oxigeno delantero (banco 1, sensor 1)",
                  g="media", c=["Sensor de oxigeno danado", "Cable quemado por el escape"],
                  p=["sensor de oxigeno"],
                  r=("media", "escape", 0.8, "amarillo", "Se cambia con una llave especial para sensor de oxigeno.")),
    "P0133": dict(d="Sensor de oxigeno delantero responde lento (banco 1, sensor 1)",
                  g="media", c=["Sensor de oxigeno viejo", "Fuga en el escape"],
                  p=["sensor de oxigeno"],
                  r=("media", "escape", 0.8, "verde", "Sube el consumo de gasolina; no es urgente.")),
    "P0135": dict(d="Falla en el calentador del sensor de oxigeno delantero (banco 1, sensor 1)",
                  g="baja", c=["Resistencia del sensor quemada", "Fusible del calentador"],
                  p=["sensor de oxigeno"],
                  r=("media", "escape", 0.8, "verde", "Revisa el fusible; casi siempre es el sensor.")),
    "P0141": dict(d="Falla en el calentador del sensor de oxigeno trasero (banco 1, sensor 2)",
                  g="baja", c=["Sensor de oxigeno trasero danado", "Cableado"],
                  p=["sensor de oxigeno"],
                  r=("media", "escape", 0.8, "verde", "No afecta como maneja el carro; si la verificacion.")),
    "P0172": dict(d="Sistema demasiado rico (banco 1): entra mucha gasolina o poco aire",
                  g="media", c=["Inyector goteando", "Sensor MAF sucio", "Filtro de aire tapado",
                               "Regulador de presion de gasolina"],
                  p=["filtro de aire", "sensor MAF", "inyector"],
                  r=("taller", "motor", 1.5, "amarillo", "Puede ensuciar bujias y danar el catalizador.")),
    "P0174": dict(d="Sistema demasiado pobre (banco 2)",
                  g="media", c=["Fuga de vacio", "Sensor MAF sucio", "Bomba de gasolina debil"],
                  p=["sensor MAF", "filtro de gasolina"],
                  r=("taller", "motor", 1.5, "amarillo", "Si sale junto con P0171 casi siempre es fuga de vacio.")),
    "P0175": dict(d="Sistema demasiado rico (banco 2)",
                  g="media", c=["Inyector goteando", "Sensor MAF", "Presion de gasolina alta"],
                  p=["sensor MAF", "inyector"],
                  r=("taller", "motor", 1.5, "amarillo", "Puede danar el catalizador si se deja mucho tiempo.")),
    "P0201": dict(d="Falla en el circuito del inyector del cilindro 1",
                  g="alta", c=["Inyector danado", "Cable o conector del inyector"],
                  p=["inyector"],
                  r=("taller", "motor", 1.5, "amarillo", "El motor va a temblar; revisa el conector primero.")),
    "P0217": dict(d="Motor sobrecalentado",
                  g="alta", c=["Anticongelante bajo o fuga", "Ventilador no prende", "Bomba de agua",
                               "Termostato pegado cerrado", "Radiador tapado"],
                  p=["anticongelante", "termostato", "bomba de agua", "ventilador del radiador"],
                  r=("taller", "enfriamiento", 2.0, "rojo",
                     "APAGA EL MOTOR. Manejar sobrecalentado puede danar la cabeza (junta) del motor. "
                     "No abras el radiador caliente.")),
    "P0230": dict(d="Falla en el circuito de la bomba de gasolina",
                  g="alta", c=["Relevador de la bomba", "Fusible", "Bomba de gasolina danada"],
                  p=["bomba de gasolina"],
                  r=("taller", "motor", 2.5, "rojo", "El carro puede apagarse o no arrancar.")),
    "P0299": dict(d="Turbo con poca presion (underboost)",
                  g="media", c=["Fuga en mangueras del turbo", "Valvula wastegate", "Turbo desgastado"],
                  p=["turbo"],
                  r=("taller", "motor", 2.0, "amarillo", "Pierde fuerza; revisa mangueras y abrazaderas.")),
    # ---- Encendido y fallas de cilindro (P03xx) ----
    "P0302": dict(d="Falla de encendido en el cilindro 2", g="alta",
                  c=["Bujia del cilindro 2", "Bobina del cilindro 2", "Inyector 2"],
                  p=["bujias", "bobina de encendido"],
                  r=("media", "motor", 1.0, "rojo",
                     "Cambia la bobina de lugar: si la falla se mueve de cilindro, es la bobina.")),
    "P0303": dict(d="Falla de encendido en el cilindro 3", g="alta",
                  c=["Bujia del cilindro 3", "Bobina del cilindro 3", "Inyector 3"],
                  p=["bujias", "bobina de encendido"],
                  r=("media", "motor", 1.0, "rojo", "Manejar asi puede danar el catalizador.")),
    "P0304": dict(d="Falla de encendido en el cilindro 4", g="alta",
                  c=["Bujia del cilindro 4", "Bobina del cilindro 4", "Inyector 4"],
                  p=["bujias", "bobina de encendido"],
                  r=("media", "motor", 1.0, "rojo", "Manejar asi puede danar el catalizador.")),
    "P0325": dict(d="Falla en el circuito del sensor de detonacion (cascabeleo)",
                  g="media", c=["Sensor de detonacion danado", "Cableado"],
                  p=["sensor de detonacion"],
                  r=("taller", "motor", 1.5, "amarillo",
                     "La computadora atrasa el tiempo para proteger el motor: pierde fuerza.")),
    "P0335": dict(d="Falla en el sensor de posicion del ciguenal (CKP)",
                  g="alta", c=["Sensor de ciguenal danado", "Cableado", "Rueda dentada danada"],
                  p=["sensor de ciguenal"],
                  r=("taller", "motor", 1.0, "rojo", "El carro puede apagarse en movimiento o no arrancar.")),
    "P0340": dict(d="Falla en el sensor de posicion del arbol de levas (CMP)",
                  g="alta", c=["Sensor de arbol de levas danado", "Cableado", "Distribucion"],
                  p=["sensor de arbol de levas"],
                  r=("media", "motor", 0.8, "amarillo", "Puede tardar en arrancar; el sensor es accesible.")),
    "P0351": dict(d="Falla en el circuito de la bobina de encendido A (cilindro 1)",
                  g="alta", c=["Bobina danada", "Conector de la bobina"],
                  p=["bobina de encendido"],
                  r=("media", "motor", 0.5, "rojo", "La bobina se cambia con un dado; el motor va a temblar.")),
    # ---- Emisiones (P04xx) ----
    "P0400": dict(d="Falla en el flujo de recirculacion de gases (EGR)",
                  g="media", c=["Valvula EGR tapada de carbon", "Conductos EGR tapados"],
                  p=["valvula EGR"],
                  r=("taller", "motor", 1.5, "amarillo", "Puede cascabelear; muchas veces se limpia en vez de cambiar.")),
    "P0401": dict(d="Flujo insuficiente de recirculacion de gases (EGR)",
                  g="media", c=["Carbon en la valvula EGR o sus conductos", "Valvula EGR danada"],
                  p=["valvula EGR"],
                  r=("taller", "motor", 1.5, "verde", "No suele afectar el manejo, pero no pasa verificacion.")),
    "P0411": dict(d="Flujo incorrecto del sistema de aire secundario",
                  g="baja", c=["Bomba de aire secundario", "Valvula de retencion"],
                  p=["bomba de aire secundario"],
                  r=("taller", "escape", 1.5, "verde", "Solo afecta emisiones en arranque en frio.")),
    "P0430": dict(d="Eficiencia del catalizador por debajo del limite (banco 2)",
                  g="media", c=["Catalizador desgastado", "Sensor de oxigeno trasero"],
                  p=["sensor de oxigeno", "convertidor catalitico"],
                  r=("taller", "escape", 2.0, "amarillo", "Revisa primero que no haya fallas de encendido.")),
    "P0440": dict(d="Falla en el sistema de vapores de gasolina (EVAP)",
                  g="baja", c=["Tapon de gasolina", "Solenoide de purga", "Manguera EVAP"],
                  p=["tapon de gasolina", "solenoide de purga EVAP"],
                  r=("facil", "general", 0.3, "verde", "Empieza por el tapon de gasolina.")),
    "P0446": dict(d="Falla en el control de ventilacion del sistema EVAP",
                  g="baja", c=["Valvula de ventilacion EVAP", "Canister tapado"],
                  p=["valvula de ventilacion EVAP"],
                  r=("taller", "general", 1.0, "verde", "Puede costar trabajo cargar gasolina; no es urgente.")),
    "P0455": dict(d="Fuga grande en el sistema de vapores de gasolina (EVAP)",
                  g="baja", c=["Tapon de gasolina flojo o sin poner", "Manguera EVAP suelta"],
                  p=["tapon de gasolina"],
                  r=("facil", "general", 0.2, "verde", "Revisa que el tapon este puesto y de 'clic'.")),
    "P0456": dict(d="Fuga muy pequena en el sistema de vapores de gasolina (EVAP)",
                  g="baja", c=["Empaque del tapon de gasolina", "Manguera EVAP fisurada"],
                  p=["tapon de gasolina"],
                  r=("facil", "general", 0.2, "verde", "Casi siempre el tapon; se borra solo tras varios dias.")),
    "P0480": dict(d="Falla en el control del ventilador del radiador 1",
                  g="alta", c=["Relevador del ventilador", "Fusible", "Motor del ventilador"],
                  p=["ventilador del radiador"],
                  r=("media", "enfriamiento", 1.0, "rojo",
                     "Sin ventilador el motor se sobrecalienta en trafico. Revisa fusible y relevador.")),
    # ---- Velocidad y marcha minima (P05xx) ----
    "P0500": dict(d="Falla en el sensor de velocidad del vehiculo (VSS)",
                  g="media", c=["Sensor de velocidad danado", "Cableado"],
                  p=["sensor de velocidad"],
                  r=("media", "transmision", 1.0, "amarillo",
                     "El velocimetro puede fallar y la transmision cambiar raro.")),
    "P0505": dict(d="Falla en el control de la marcha minima (IAC)",
                  g="media", c=["Valvula IAC sucia", "Cuerpo de aceleracion sucio", "Fuga de vacio"],
                  p=["cuerpo de aceleracion"],
                  r=("facil", "motor", 0.5, "verde", "Muchas veces se arregla limpiando el cuerpo de aceleracion.")),
    "P0506": dict(d="Marcha minima mas baja de lo esperado",
                  g="baja", c=["Cuerpo de aceleracion sucio", "Valvula IAC"],
                  p=["cuerpo de aceleracion"],
                  r=("facil", "motor", 0.5, "verde", "Limpia el cuerpo de aceleracion.")),
    "P0507": dict(d="Marcha minima mas alta de lo esperado",
                  g="baja", c=["Fuga de vacio", "Valvula IAC pegada", "Cuerpo de aceleracion sucio"],
                  p=["cuerpo de aceleracion", "valvula PCV"],
                  r=("media", "motor", 0.5, "verde", "Busca mangueras de vacio rotas.")),
    "P0520": dict(d="Falla en el sensor o interruptor de presion de aceite",
                  g="alta", c=["Sensor de presion de aceite danado", "Aceite bajo", "Bomba de aceite"],
                  p=["sensor de presion de aceite", "aceite de motor"],
                  r=("media", "motor", 0.8, "rojo",
                     "REVISA EL NIVEL DE ACEITE YA. Si el testigo de aceite prende, apaga el motor.")),
    # ---- Computadora (P06xx) ----
    "P0600": dict(d="Falla en la comunicacion interna de la computadora (ECM)",
                  g="alta", c=["Bateria debil", "Tierra (masa) floja", "Computadora danada"],
                  p=["bateria"],
                  r=("taller", "electrico", 1.5, "amarillo", "Revisa bateria y tierras antes de culpar a la computadora.")),
    "P0606": dict(d="Falla del procesador de la computadora del motor (ECM/PCM)",
                  g="alta", c=["Computadora danada", "Voltaje inestable"],
                  p=["bateria"],
                  r=("taller", "electrico", 2.0, "amarillo", "Necesita escaner profesional y reprogramacion.")),
    # ---- Transmision (P07xx - P08xx) ----
    "P0705": dict(d="Falla en el sensor de rango de la transmision (selector PRNDL)",
                  g="media", c=["Sensor de rango desajustado", "Cableado"],
                  p=["sensor de rango de transmision"],
                  r=("taller", "transmision", 1.5, "amarillo", "Puede no arrancar en P o N, o no encender luces de reversa.")),
    "P0715": dict(d="Falla en el sensor de velocidad de entrada de la transmision",
                  g="alta", c=["Sensor de velocidad de entrada", "Cableado"],
                  p=["solenoide de transmision"],
                  r=("taller", "transmision", 2.0, "rojo", "La transmision puede quedarse en una sola velocidad.")),
    "P0720": dict(d="Falla en el sensor de velocidad de salida de la transmision",
                  g="alta", c=["Sensor de velocidad de salida", "Cableado"],
                  p=["sensor de velocidad"],
                  r=("taller", "transmision", 1.5, "amarillo", "Cambios bruscos y velocimetro erratico.")),
    "P0730": dict(d="Relacion de engranes incorrecta en la transmision (patina)",
                  g="alta", c=["Aceite de transmision bajo o quemado", "Solenoides", "Clutches internos gastados"],
                  p=["aceite de transmision", "solenoide de transmision"],
                  r=("taller", "transmision", 3.0, "rojo", "Revisa el aceite de transmision. Manejar asi la termina de romper.")),
    "P0741": dict(d="Embrague del convertidor de par no se acopla (patina)",
                  g="alta", c=["Solenoide TCC", "Aceite de transmision degradado", "Convertidor de par"],
                  p=["solenoide de transmision", "aceite de transmision"],
                  r=("taller", "transmision", 3.0, "amarillo", "Sube el consumo y calienta la transmision.")),
    "P0750": dict(d="Falla en el solenoide de cambios A de la transmision",
                  g="alta", c=["Solenoide de cambios", "Cableado", "Aceite sucio"],
                  p=["solenoide de transmision"],
                  r=("taller", "transmision", 2.5, "rojo", "La transmision puede quedar en modo seguro (una sola marcha).")),
    "P0841": dict(d="Sensor de presion del aceite de transmision fuera de rango",
                  g="alta", c=["Aceite de transmision bajo", "Sensor de presion", "Cuerpo de valvulas"],
                  p=["aceite de transmision"],
                  r=("taller", "transmision", 2.0, "amarillo", "Revisa nivel de aceite de transmision.")),
    # ---- Acelerador electronico y mezcla (P2xxx) ----
    "P2135": dict(d="Los sensores del acelerador A y B no coinciden (acelerador electronico)",
                  g="alta", c=["Cuerpo de aceleracion", "Pedal del acelerador", "Cableado"],
                  p=["cuerpo de aceleracion"],
                  r=("taller", "motor", 1.5, "rojo", "El carro entra en 'modo seguro' y casi no acelera.")),
    "P2187": dict(d="Sistema demasiado pobre en marcha minima (banco 1)",
                  g="media", c=["Fuga de vacio", "Valvula PCV rota", "Empaque del multiple de admision"],
                  p=["valvula PCV"],
                  r=("taller", "motor", 1.5, "amarillo", "Tipico de fuga de vacio o valvula PCV.")),
    # ---- Chasis / frenos (C), carroceria (B) y red (U) ----
    "C0035": dict(d="Falla en el sensor de velocidad de la rueda delantera izquierda (ABS)",
                  g="media", c=["Sensor ABS sucio o danado", "Cable del sensor roto", "Anillo dentado danado"],
                  p=["sensor ABS"],
                  r=("media", "frenos", 1.0, "amarillo",
                     "Los frenos normales funcionan, pero sin ABS: frena con cuidado en piso mojado.")),
    "C0040": dict(d="Falla en el sensor de velocidad de la rueda delantera derecha (ABS)",
                  g="media", c=["Sensor ABS sucio o danado", "Cable del sensor roto"],
                  p=["sensor ABS"],
                  r=("media", "frenos", 1.0, "amarillo", "Sin ABS ni control de traccion hasta repararlo.")),
    "B0001": dict(d="Falla en el circuito de la bolsa de aire del conductor (airbag)",
                  g="alta", c=["Resorte de reloj (clockspring) del volante", "Conector de la bolsa", "Modulo SRS"],
                  p=["resorte de reloj del volante"],
                  r=("taller", "electrico", 1.5, "amarillo",
                     "La bolsa de aire podria NO abrir en un choque. No manipules el sistema tu mismo.")),
    "U0100": dict(d="Se perdio la comunicacion con la computadora del motor (ECM/PCM)",
                  g="alta", c=["Bateria debil", "Fusible de la computadora", "Cableado de red CAN"],
                  p=["bateria"],
                  r=("taller", "electrico", 1.5, "rojo", "Puede apagarse o no arrancar; revisa bateria y fusibles.")),
    "U0101": dict(d="Se perdio la comunicacion con la computadora de la transmision (TCM)",
                  g="alta", c=["Fusible de la TCM", "Cableado CAN", "TCM danada"],
                  p=["bateria"],
                  r=("taller", "electrico", 1.5, "amarillo", "La transmision puede quedar en modo seguro.")),
    "U0121": dict(d="Se perdio la comunicacion con el modulo de frenos ABS",
                  g="media", c=["Fusible del ABS", "Conector del modulo ABS", "Modulo ABS danado"],
                  p=["sensor ABS"],
                  r=("taller", "frenos", 1.5, "amarillo", "Se apagan ABS y control de traccion.")),
}

CODIGOS_EXTRA = {codigo: {"descripcion": v["d"], "gravedad": v["g"], "causas": v["c"], "piezas": v["p"]}
                 for codigo, v in _CODIGOS.items()}
REPARACION_EXTRA = {codigo: dict(zip(("dificultad", "especialidad", "horas_mano_obra", "urgencia", "nota"), v["r"]))
                    for codigo, v in _CODIGOS.items()}

# ---------------------------------------------------------------------------
# Piezas nuevas para la tienda local (precios simulados en MXN) y su nombre en ingles para eBay
# ---------------------------------------------------------------------------
CATALOGO_EXTRA = {
    "sensor de temperatura del motor": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 420, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Walker", "precio": 350, "envio": "Recoger hoy"}],
    "sensor de temperatura de aire": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 280, "envio": "2 dias"}],
    "sensor MAP": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 980, "envio": "Manana"},
        {"tienda": "Mercado Libre", "marca": "Bosch", "precio": 860, "envio": "2 dias"}],
    "sensor TPS": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 760, "envio": "Recoger hoy"}],
    "cuerpo de aceleracion": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 2900, "envio": "3 dias"},
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 3600, "envio": "Manana"}],
    "sensor de ciguenal": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 690, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Walker", "precio": 590, "envio": "Manana"}],
    "sensor de arbol de levas": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 650, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 420, "envio": "2 dias"}],
    "sensor de detonacion": [
        {"tienda": "Mercado Libre", "marca": "Bosch", "precio": 780, "envio": "2 dias"}],
    "solenoide VVT": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 950, "envio": "3 dias"}],
    "inyector": [
        {"tienda": "AutoZone", "marca": "Bosch (pieza)", "precio": 1150, "envio": "Manana"},
        {"tienda": "Mercado Libre", "marca": "Generico (pieza)", "precio": 720, "envio": "3 dias"}],
    "bomba de gasolina": [
        {"tienda": "AutoZone", "marca": "Duralast (con flotador)", "precio": 2600, "envio": "Manana"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Bosch", "precio": 2950, "envio": "2 dias"}],
    "valvula EGR": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 1800, "envio": "3 dias"}],
    "valvula PCV": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 180, "envio": "Recoger hoy"}],
    "solenoide de purga EVAP": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 520, "envio": "2 dias"}],
    "valvula de ventilacion EVAP": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 640, "envio": "3 dias"}],
    "bomba de agua": [
        {"tienda": "AutoZone", "marca": "Gates", "precio": 1250, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Aisin", "precio": 1390, "envio": "Manana"}],
    "ventilador del radiador": [
        {"tienda": "Mercado Libre", "marca": "Generico (con motor)", "precio": 1900, "envio": "3 dias"}],
    "anticongelante": [
        {"tienda": "Walmart", "marca": "Prestone 50/50 (3.78 L)", "precio": 260, "envio": "Recoger hoy"},
        {"tienda": "AutoZone", "marca": "Zerex 50/50 (3.78 L)", "precio": 310, "envio": "Recoger hoy"}],
    "sensor de velocidad": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 620, "envio": "Manana"}],
    "sensor de presion de aceite": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 290, "envio": "Recoger hoy"}],
    "solenoide de transmision": [
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 1400, "envio": "4 dias"}],
    "sensor ABS": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 850, "envio": "Manana"},
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 480, "envio": "2 dias"}],
    "filtro de aire": [
        {"tienda": "Walmart", "marca": "Gonher", "precio": 180, "envio": "Recoger hoy"},
        {"tienda": "AutoZone", "marca": "Fram", "precio": 240, "envio": "Recoger hoy"}],
    "balatas": [
        {"tienda": "AutoZone", "marca": "Duralast ceramica (delanteras)", "precio": 890, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Brembo (delanteras)", "precio": 1150, "envio": "Manana"}],
}

PIEZAS_EN_INGLES_EXTRA = {
    "sensor de temperatura del motor": "coolant temperature sensor",
    "sensor de temperatura de aire": "intake air temperature sensor", "sensor MAP": "MAP sensor",
    "sensor TPS": "throttle position sensor", "cuerpo de aceleracion": "throttle body",
    "sensor de ciguenal": "crankshaft position sensor", "sensor de arbol de levas": "camshaft position sensor",
    "sensor de detonacion": "knock sensor", "solenoide VVT": "VVT solenoid", "inyector": "fuel injector",
    "bomba de gasolina": "fuel pump", "valvula EGR": "EGR valve", "valvula PCV": "PCV valve",
    "solenoide de purga EVAP": "EVAP purge solenoid", "valvula de ventilacion EVAP": "EVAP vent valve",
    "bomba de agua": "water pump", "ventilador del radiador": "radiator cooling fan",
    "anticongelante": "antifreeze coolant", "sensor de velocidad": "vehicle speed sensor",
    "sensor de presion de aceite": "oil pressure sensor", "solenoide de transmision": "transmission shift solenoid",
    "sensor ABS": "ABS wheel speed sensor", "filtro de aire": "engine air filter", "balatas": "brake pads",
    "turbo": "turbocharger", "bomba de aire secundario": "secondary air pump",
    "sensor de rango de transmision": "transmission range sensor", "resorte de reloj del volante": "clock spring",
}

# ---------------------------------------------------------------------------
# Como leer CUALQUIER codigo (aunque no este en la base): letra + numeros
# ---------------------------------------------------------------------------
SISTEMAS = {"P": "motor y transmision (powertrain)", "C": "chasis: frenos ABS, direccion y suspension",
            "B": "carroceria: bolsas de aire, aire acondicionado, seguros, asientos",
            "U": "red de comunicacion entre computadoras del carro"}

FAMILIAS_P = {
    "0": "medicion de aire y combustible, y control de emisiones auxiliares",
    "1": "medicion de aire y combustible (sensores MAF, MAP, temperatura, oxigeno, mezcla)",
    "2": "medicion de combustible (inyectores, bomba de gasolina, turbo)",
    "3": "sistema de encendido o fallas de cilindro (bujias, bobinas, sensores de ciguenal/levas)",
    "4": "control de emisiones (EGR, EVAP, catalizador, aire secundario)",
    "5": "velocidad del vehiculo, marcha minima y entradas auxiliares (velocidad, presion de aceite)",
    "6": "computadora del carro y sus circuitos de salida",
    "7": "transmision", "8": "transmision", "9": "transmision y entradas/salidas de control",
    "A": "sistema hibrido o electrico", "B": "sistema hibrido o electrico", "C": "sistema hibrido o electrico",
}


def familia_codigo(codigo: str) -> dict | None:
    """Explica un codigo por su estructura, ej. P0455 -> motor, generico, emisiones."""
    codigo = codigo.strip().upper()
    if len(codigo) != 5 or codigo[0] not in SISTEMAS or not codigo[1:].isalnum():
        return None
    tipo = ("generico (igual en todas las marcas)" if codigo[1] in "02"
            else "del fabricante (depende de la marca; conviene un escaner de agencia)")
    familia = {"sistema": SISTEMAS[codigo[0]], "tipo": tipo}
    if codigo[0] == "P":
        familia["subsistema"] = FAMILIAS_P.get(codigo[2], "otro")
    return familia


# ---------------------------------------------------------------------------
# Guia de sintomas y testigos del tablero (para dudas del cliente)
# ---------------------------------------------------------------------------
GUIA = [
    {"titulo": "Testigo de check engine (motor) prendido fijo",
     "palabras": ["check engine", "testigo del motor", "foco del motor", "luz del motor", "check", "motor amarillo"],
     "explicacion": "La computadora detecto una falla y guardo un codigo. Fijo = no es emergencia inmediata.",
     "causas": ["Tapon de gasolina flojo", "Sensor de oxigeno", "Bujias o bobinas", "Catalizador"],
     "que_hacer": "Escanea el carro para leer el codigo. Puedes seguir manejando con cuidado.",
     "urgencia": "amarillo", "especialidad": "general", "codigos": ["P0420", "P0171", "P0442"]},
    {"titulo": "Testigo de check engine PARPADEANDO",
     "palabras": ["parpadea", "parpadeando", "titila", "intermitente", "testigo del motor parpadea",
                  "check engine parpadea"],
     "explicacion": "Hay fallas de encendido fuertes: entra gasolina sin quemar al catalizador y lo puede destruir.",
     "causas": ["Bujias", "Bobinas de encendido", "Inyectores"],
     "que_hacer": "Baja la velocidad, evita acelerar fuerte y llevalo a revisar HOY. Escanea el carro.",
     "urgencia": "rojo", "especialidad": "motor", "codigos": ["P0300", "P0301", "P0302"]},
    {"titulo": "Testigo de aceite (aceitera roja)",
     "palabras": ["testigo de aceite", "luz de aceite", "aceitera", "foco del aceite", "presion de aceite"],
     "explicacion": "La presion de aceite es baja. Sin aceite el motor se desbiela en minutos.",
     "causas": ["Aceite muy bajo", "Fuga de aceite", "Bomba de aceite", "Sensor de presion"],
     "que_hacer": "Orillate y APAGA EL MOTOR. Revisa la varilla; si esta bajo, rellena. Si sigue prendido, grua.",
     "urgencia": "rojo", "especialidad": "motor", "codigos": ["P0520"]},
    {"titulo": "Testigo o reloj de temperatura alta / se calienta",
     "palabras": ["temperatura", "se calienta", "sobrecalent", "calentando", "vapor", "humo del cofre",
                  "termometro", "se recalienta"],
     "explicacion": "El motor esta mas caliente de lo normal. Puede danar la junta de la cabeza.",
     "causas": ["Anticongelante bajo o fuga", "Ventilador no prende", "Termostato pegado", "Bomba de agua",
                "Radiador tapado"],
     "que_hacer": "Prende la calefaccion al maximo, orillate y apaga el motor. NO abras el radiador caliente. "
                  "Espera 30 min y revisa el anticongelante.",
     "urgencia": "rojo", "especialidad": "enfriamiento", "codigos": ["P0217", "P0480", "P0118"]},
    {"titulo": "Testigo de bateria / carga",
     "palabras": ["testigo de bateria", "luz de bateria", "foco de la bateria", "no carga", "alternador"],
     "explicacion": "El alternador no esta cargando: el carro funciona solo con la bateria hasta que se acabe.",
     "causas": ["Alternador", "Banda del alternador rota o floja", "Terminales sulfatadas"],
     "que_hacer": "Apaga radio y aire, y ve directo a un taller o a casa. Puede apagarse en el camino.",
     "urgencia": "amarillo", "especialidad": "electrico", "codigos": ["P0562"]},
    {"titulo": "No arranca",
     "palabras": ["no arranca", "no prende", "no enciende", "no quiere arrancar", "no da marcha", "hace clic",
                  "tac tac", "no jala la marcha"],
     "explicacion": "Si hace 'clic' o no gira: casi siempre bateria. Si gira pero no prende: gasolina o chispa.",
     "causas": ["Bateria descargada", "Terminales flojas", "Marcha", "Bomba de gasolina", "Sensor de ciguenal"],
     "que_hacer": "Prueba pasar corriente. Si gira pero no prende, revisa si tiene gasolina y escanea el carro.",
     "urgencia": "amarillo", "especialidad": "electrico", "codigos": ["P0335", "P0230", "P0562"]},
    {"titulo": "Humo blanco por el escape",
     "palabras": ["humo blanco"],
     "explicacion": "Un poco al arrancar en frio es vapor normal. Mucho y constante con olor dulce = anticongelante "
                    "quemandose.",
     "causas": ["Junta de cabeza danada", "Cabeza del motor fisurada"],
     "que_hacer": "Revisa si baja el anticongelante. Si si, llevalo al taller y no lo sobrecalientes.",
     "urgencia": "rojo", "especialidad": "motor", "codigos": []},
    {"titulo": "Humo azul por el escape",
     "palabras": ["humo azul", "humo gris", "quema aceite", "consume aceite"],
     "explicacion": "El motor esta quemando aceite.",
     "causas": ["Anillos de piston gastados", "Sellos de valvula", "Turbo con fuga", "Valvula PCV"],
     "que_hacer": "Revisa el nivel de aceite seguido y rellena. Llevalo a diagnostico de motor.",
     "urgencia": "amarillo", "especialidad": "motor", "codigos": ["P0300"]},
    {"titulo": "Humo negro por el escape",
     "palabras": ["humo negro"],
     "explicacion": "Esta quemando demasiada gasolina (mezcla rica).",
     "causas": ["Filtro de aire tapado", "Inyector goteando", "Sensor MAF u oxigeno"],
     "que_hacer": "Cambia el filtro de aire y escanea el carro. Gasta mas gasolina y puede danar el catalizador.",
     "urgencia": "amarillo", "especialidad": "motor", "codigos": ["P0172", "P0175"]},
    {"titulo": "Rechinido o ruido metalico al frenar",
     "palabras": ["rechina", "rechinido", "chilla al frenar", "ruido al frenar", "frenos suenan", "metal al frenar",
                  "balatas"],
     "explicacion": "Las balatas tienen un aviso metalico que chilla cuando ya estan gastadas. Si truena metal con "
                    "metal, ya se acabaron y estan rayando los discos.",
     "causas": ["Balatas gastadas", "Discos rayados", "Polvo o piedritas en los frenos"],
     "que_hacer": "Cambia balatas pronto. Si suena metal con metal, no esperes: el freno pierde fuerza.",
     "urgencia": "amarillo", "especialidad": "frenos", "codigos": []},
    {"titulo": "Vibra el volante o el pedal al frenar",
     "palabras": ["vibra al frenar", "tiembla al frenar", "pedal vibra", "volante vibra al frenar"],
     "explicacion": "Los discos de freno estan alabeados (no estan parejos).",
     "causas": ["Discos de freno alabeados", "Balatas desgastadas desparejo"],
     "que_hacer": "Rectificar o cambiar discos y balatas.",
     "urgencia": "amarillo", "especialidad": "frenos", "codigos": []},
    {"titulo": "Testigo de frenos o de ABS",
     "palabras": ["testigo de frenos", "luz de frenos", "abs ", "el abs", "freno de mano", "testigo del abs"],
     "explicacion": "Rojo de frenos: freno de mano puesto o liquido de frenos bajo (peligroso). Amarillo ABS: los "
                    "frenos funcionan pero sin antibloqueo.",
     "causas": ["Liquido de frenos bajo", "Balatas muy gastadas", "Sensor ABS"],
     "que_hacer": "Si es el rojo y el freno de mano esta abajo, revisa el liquido de frenos y no manejes si baja. "
                  "Si es ABS, maneja con cuidado y escanea el carro.",
     "urgencia": "rojo", "especialidad": "frenos", "codigos": ["C0035", "C0040", "U0121"]},
    {"titulo": "El carro se jala hacia un lado",
     "palabras": ["se jala", "se va de lado", "se carga", "jala hacia", "se va hacia", "alineacion"],
     "explicacion": "Normalmente es alineacion o presion de llantas distinta entre lados.",
     "causas": ["Presion de llantas desigual", "Alineacion", "Freno pegado", "Llanta danada"],
     "que_hacer": "Revisa la presion de las 4 llantas y haz alineacion y balanceo.",
     "urgencia": "verde", "especialidad": "suspension", "codigos": []},
    {"titulo": "Vibra el volante a alta velocidad",
     "palabras": ["vibra el volante", "tiembla el volante", "vibra en carretera", "vibra a 100", "balanceo"],
     "explicacion": "Casi siempre las llantas estan desbalanceadas.",
     "causas": ["Llantas desbalanceadas", "Llanta chipoteada", "Rotulas o terminales"],
     "que_hacer": "Haz balanceo y revisa que las llantas no tengan chipotes.",
     "urgencia": "verde", "especialidad": "suspension", "codigos": []},
    {"titulo": "Golpeteo al pasar topes o baches",
     "palabras": ["topes", "baches", "golpeteo", "truena la suspension", "rebota", "amortiguador"],
     "explicacion": "Algo de la suspension esta gastado.",
     "causas": ["Amortiguadores", "Bujes", "Rotulas", "Tornillos estabilizadores"],
     "que_hacer": "Revision de suspension en un taller.",
     "urgencia": "amarillo", "especialidad": "suspension", "codigos": []},
    {"titulo": "Chillido al arrancar o al prender el aire",
     "palabras": ["chillido", "chilla al arrancar", "banda", "rechina al prender"],
     "explicacion": "La banda de accesorios esta floja o cristalizada.",
     "causas": ["Banda gastada", "Tensor de banda", "Polea"],
     "que_hacer": "Cambiar la banda; si se rompe, se apaga el alternador y la direccion se pone dura.",
     "urgencia": "amarillo", "especialidad": "general", "codigos": []},
    {"titulo": "Tironea o pierde fuerza al acelerar",
     "palabras": ["tironea", "jalonea", "pierde fuerza", "pierde potencia", "no tiene fuerza", "tiembla el motor",
                  "se tropieza", "titubea"],
     "explicacion": "El motor no esta quemando bien la mezcla.",
     "causas": ["Bujias o bobinas", "Filtro de gasolina tapado", "Sensor MAF sucio", "Cuerpo de aceleracion"],
     "que_hacer": "Escanea el carro: casi siempre deja un codigo P03xx o P01xx.",
     "urgencia": "amarillo", "especialidad": "motor", "codigos": ["P0300", "P0171", "P0101"]},
    {"titulo": "Se apaga en alto o en marcha minima",
     "palabras": ["se apaga", "se me apaga", "se muere", "se para el motor"],
     "explicacion": "La marcha minima no se sostiene.",
     "causas": ["Cuerpo de aceleracion sucio", "Fuga de vacio", "Sensor de ciguenal", "Bomba de gasolina"],
     "que_hacer": "Limpia el cuerpo de aceleracion y escanea el carro.",
     "urgencia": "amarillo", "especialidad": "motor", "codigos": ["P0505", "P0506", "P0335"]},
    {"titulo": "La transmision patina o cambia brusco",
     "palabras": ["patina", "cambios bruscos", "no cambia", "se revoluciona", "transmision", "golpe al cambiar",
                  "no entra la reversa"],
     "explicacion": "La transmision no esta acoplando bien.",
     "causas": ["Aceite de transmision bajo o quemado", "Solenoides", "Desgaste interno"],
     "que_hacer": "Revisa el aceite de transmision (color rojo, no cafe ni con olor a quemado). Taller especialista.",
     "urgencia": "rojo", "especialidad": "transmision", "codigos": ["P0730", "P0700", "P0750"]},
    {"titulo": "Mancha o fuga de liquido debajo del carro",
     "palabras": ["gotea", "fuga", "mancha", "charco", "tira liquido", "tira aceite", "pierde liquido"],
     "explicacion": "El color dice que es: verde/rosa/naranja = anticongelante; cafe o negro = aceite de motor; "
                    "rojo = transmision o direccion; azul = limpiaparabrisas; transparente sin olor = agua del aire "
                    "acondicionado (normal).",
     "causas": ["Mangueras", "Empaques", "Radiador", "Carter"],
     "que_hacer": "Pon un carton debajo una noche para ver color y lugar. Revisa los niveles.",
     "urgencia": "amarillo", "especialidad": "general", "codigos": []},
    {"titulo": "Olor a gasolina",
     "palabras": ["olor a gasolina", "huele a gasolina"],
     "explicacion": "Puede ser una fuga de gasolina (peligro de incendio) o el tapon mal cerrado.",
     "causas": ["Tapon de gasolina", "Manguera de gasolina", "Inyector con fuga", "Sistema EVAP"],
     "que_hacer": "Si gotea gasolina, no lo prendas y no fumes cerca. Si solo huele, revisa el tapon.",
     "urgencia": "rojo", "especialidad": "motor", "codigos": ["P0455", "P0442"]},
    {"titulo": "Olor a huevo podrido",
     "palabras": ["huevo podrido", "azufre"],
     "explicacion": "El catalizador se esta sobrecalentando o la mezcla esta muy rica.",
     "causas": ["Catalizador", "Mezcla rica", "Bujias"],
     "que_hacer": "Escanea el carro; no lo ignores porque el catalizador es caro.",
     "urgencia": "amarillo", "especialidad": "escape", "codigos": ["P0420", "P0172"]},
    {"titulo": "Olor a quemado",
     "palabras": ["olor a quemado", "huele a quemado", "huele a plastico"],
     "explicacion": "Puede ser aceite cayendo en el escape, frenos sobrecalentados, clutch o algo electrico.",
     "causas": ["Fuga de aceite al escape", "Freno pegado", "Clutch patinando", "Corto electrico"],
     "que_hacer": "Si huele a plastico o sale humo del tablero, apaga el carro. Revisa fugas y frenos.",
     "urgencia": "amarillo", "especialidad": "general", "codigos": []},
    {"titulo": "Gasta mucha gasolina",
     "palabras": ["gasta mucha", "consume mucha", "rinde poco", "consumo de gasolina", "gasta mas"],
     "explicacion": "El motor esta trabajando mas o quemando mas de lo necesario.",
     "causas": ["Llantas bajas", "Filtro de aire sucio", "Sensor de oxigeno", "Termostato abierto", "Bujias"],
     "que_hacer": "Revisa presion de llantas y filtro de aire, y escanea el carro.",
     "urgencia": "verde", "especialidad": "motor", "codigos": ["P0133", "P0128", "P0172"]},
    {"titulo": "El aire acondicionado no enfria",
     "palabras": ["aire acondicionado", "clima no enfria", "no enfria", "a/c"],
     "explicacion": "Normalmente le falta gas refrigerante o el compresor no acopla.",
     "causas": ["Fuga de gas", "Compresor", "Ventilador del condensador", "Fusible o relevador"],
     "que_hacer": "Llevalo a un taller de aire acondicionado para revisar fugas y carga de gas.",
     "urgencia": "verde", "especialidad": "electrico", "codigos": []},
    {"titulo": "Testigo de presion de llantas (TPMS)",
     "palabras": ["presion de llantas", "testigo de llantas", "llanta baja", "tpms", "llantas"],
     "explicacion": "Una o mas llantas tienen poca presion (o falla un sensor).",
     "causas": ["Llanta baja o ponchada", "Cambio de temperatura", "Sensor TPMS sin bateria"],
     "que_hacer": "Revisa y calibra las llantas a la presion de la etiqueta de la puerta del conductor.",
     "urgencia": "amarillo", "especialidad": "suspension", "codigos": []},
    {"titulo": "Testigo de bolsa de aire (airbag)",
     "palabras": ["airbag", "bolsa de aire", "testigo de la bolsa"],
     "explicacion": "El sistema de bolsas de aire tiene una falla: podria no abrir en un choque.",
     "causas": ["Resorte de reloj del volante", "Conector debajo del asiento", "Modulo SRS"],
     "que_hacer": "Llevalo a revisar con un escaner que lea codigos B (carroceria). No lo manipules tu.",
     "urgencia": "amarillo", "especialidad": "electrico", "codigos": ["B0001"]},
]


def _normalizar(texto: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


# Palabras que la gente usa para lo mismo
SINONIMOS = {"foquito": "testigo", "foco": "testigo", "luz": "testigo", "lucecita": "testigo", "indicador": "testigo",
             "focos": "testigo", "luces": "testigo", "prende": "prendio", "prendido": "prendio", "enciende": "prendio",
             "auto": "carro", "coche": "carro", "rechinan": "rechina", "rechinar": "rechina", "chillan": "chilla",
             "frenar": "freno", "frenos": "freno", "freno": "freno", "frenando": "freno", "llanta": "llantas",
             "gotea": "gotea", "goteando": "gotea", "liquido": "liquido", "huele": "olor", "olor": "olor"}
_VACIAS = {"de", "del", "la", "el", "los", "las", "al", "en", "un", "una", "se", "a", "mi", "me", "le", "y", "que",
           "con", "por", "es", "esta", "hay"}


def _palabras(texto: str) -> list[str]:
    import re
    return [SINONIMOS.get(p, p) for p in re.findall(r"[a-z0-9/]+", _normalizar(texto)) if p not in _VACIAS]


def _coincide(frase: str, palabras_texto: list[str]) -> bool:
    """Todas las palabras de la frase aparecen en la duda (en cualquier orden)."""
    return all(any(t.startswith(p) for t in palabras_texto) for p in _palabras(frase))


def buscar_en_guia(pregunta: str, maximo: int = 3) -> list[dict]:
    """Regresa las entradas de la guia que mas se parecen a la duda del cliente."""
    texto = _palabras(pregunta)
    puntajes = []
    for entrada in GUIA:
        puntos = sum(len(p) for p in entrada["palabras"] if _palabras(p) and _coincide(p, texto))
        if puntos:
            puntajes.append((puntos, entrada))
    puntajes.sort(key=lambda x: x[0], reverse=True)
    return [{k: v for k, v in e.items() if k != "palabras"} for _, e in puntajes[:maximo]]
