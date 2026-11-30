# Modelos de carros de ejemplo

Carros para probar a MecaBot. Todos tienen especificación de aceite en `datos.py`, así que la revisión de aceite da el tipo y los litros correctos.

| # | Marca | Modelo | Año | Kilometraje | Escenario sugerido |
|---|---|---|---|---|---|
| 1 | Nissan | Versa | 2018 | 85,000 km | `falla_encendido` |
| 2 | Chevrolet | Aveo | 2016 | 132,400 km | `electrico` |
| 3 | Volkswagen | Jetta | 2020 | 48,700 km | `mezcla_pobre` |
| 4 | Toyota | Corolla | 2015 | 168,900 km | `catalizador` |
| 5 | Honda | Civic | 2022 | 21,300 km | `sano` |

## Cómo usarlos

Corre el agente con el escenario sugerido:

```powershell
python agente.py --escenario electrico
```

Y en el chat dile, por ejemplo:

- `tengo un Chevrolet Aveo 2016 con 132400 km, escanea mi carro y dime que tiene`
- `tengo un Volkswagen Jetta 2020 con 48700 km, me toca cambio de aceite?`
- `tengo un Toyota Corolla 2015 con 168900 km, escanea mi carro y dime cuanto cuestan las piezas`

El agente solo recuerda **un carro a la vez**. Si le dices otro carro, reemplaza al anterior en la memoria.
