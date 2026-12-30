# Una hora con una pinza cartesiana

Trabaja desde la raíz después de `uv sync --frozen`. Guarda cada ensayo en una carpeta
nueva. Antes de ejecutar cada paso escribe una predicción. Las cifras que siguen son
ejemplos medidos en desarrollo, no condiciones que deba cumplir tu modificación.

## 0–10 min · Leer la máquina

Abre assets/workcell.xml. worldbody fija la mesa. Un body define un sistema de coordenadas
que heredan sus hijos; joint permite movimiento relativo. Los geom definen superficies
y masa. El site tcp es un punto de medida, no una pieza sólida. Busca los actuator:
¿qué articulación arrastra la pinza de la mesa al recipiente?

La caja naranja tiene size=".012 .015 .015". Son **semidimensiones** en metros: mide
24 × 30 × 30 mm. Copia el XML y el TOML a assets/practice.xml y configs/practice.toml.
Cambia scene en esa copia a "../assets/practice.xml". Prueba cambiar .012 por .013
solo en el bloque. Predicción: el cierre medido debería ser mayor aunque la orden
siga siendo 20 mm. Comprueba min_opening_m en episodes/S001/nominal/result.json.

```sh
uv run robot-lab demo --config configs/practice.toml --out runs/thicker --no-render
uv run robot-lab compare --suite dev --out runs/lesson --no-render
```

## 10–20 min · Mandar y medir

Abre controller.py y simulation.py. Inicia `./scripts/mac-view.sh --speed 0.25`
(en Linux, `uv run robot-lab view --speed 0.25`). Pausa con espacio al cerrar.
N avanza 2 ms, no una orden completa. C cambia de cámara. R restaura el estado inicial.
¿Se mueve la pieza aunque la orden no haya cambiado? Revisa estos datos en otra terminal:

```sh
uv run python - <<'PY'
import numpy as np
from robot_lab.config import load, DEFAULT
from robot_lab.simulation import restore, ORDER
_,m=load(DEFAULT)
a=np.load('runs/lesson/episodes/S001/nominal/trajectory.npz')
for k in [600,700,800,801,805,1200]:
    d=restore(m,a['states'][k])
    print(k, 'qpos', d.qpos[ORDER], 'qvel', d.qvel[ORDER], 'ctrl', d.ctrl)
PY
```

qpos es la posición, qvel la velocidad y ctrl la consigna mantenida hasta ese estado.
En el tick k se guarda el estado **antes** de aplicar la acción nueva. Para ver la
nueva orden en k=800 consulta a['actions'][160]. La fuerza tiene límite y la pieza
se opone al cierre. Cambia closed_mm a 22 en la copia y compara el error al cerrar.

## 20–35 min · Predecir el contacto

Vuelve al XML original en tu copia del TOML. Abre el dibujo de Gravity Works o dibuja
dos rectas a ±20 mm del centro. Con medio bloque de 12 mm quedan 8 mm. Para 52 mm
quedan 14. Esta cuenta no predice el movimiento que provoca un choque.

Prueba con 0, 8 y 16 para cada apertura, por ejemplo:

```sh
./scripts/mac-view.sh --controller nominal --offset-mm 16 --speed 0.5
./scripts/mac-view.sh --controller wide --offset-mm 16 --speed 0.5
```

Busca S001, S005 y S009 de **lesson** (los IDs del estudio oficial son distintos).
Anota primero si esperas que agarre, roce o empuje. Luego compara bilateral_lift_ticks,
lift_peak_m y max_tracking_m.descend con tus notas. En desarrollo, a +12 mm (S007)
solo wide entregó. Prueba opening_mm = 48.0 en tu copia: ¿qué ocurre justo al límite?

## 35–45 min · Ser el árbitro

Abre evaluation.py y runs/lesson/episodes/S001/nominal/events.jsonl. Reconstruye la
secuencia desde descend. En nuestra prueba hubo enter en 2107, exit en 2121 y otra
entrada en 2132. El primer intervalo se perdió por penetración transitoria en el fondo.
Cuenta 500 intervalos desde la segunda entrada: la entrega se verificó en 2632, antes
del retorno completo en 3059. No son 500 fotografías; la cámara solo toma una cada
100 ticks y puede saltarse el evento entero.

Cambia dwell_s a 0.5 en la copia, dejando el resto como en el original. Predice cuánto
cambiarán verified_delivery y motion_completed. Verifícalo con un nuevo demo.

## 45–60 min · Reproducir o volver a ensayar

```sh
uv run robot-lab replay runs/lesson --scenario S007 --controller nominal
uv run robot-lab compare --suite dev --config configs/practice.toml --out runs/variation --no-render
```

Abre replay.py. El primer comando recupera los bytes iniciales y reinyecta las
consignas originales. No llama a Scripted.act. Busca first_divergent_tick y el error
angular. Para el segundo comando deja un solo cambio en tu copia: opening_mm de
nominal a 48. Compara pairs.csv de ambas carpetas y las columnas M,D de results.csv.
Si mejora S007, ¿hay otro ID que haya empeorado? ¿Qué más ha cambiado además del hueco
al recorrer una distancia mayor en los mismos 0,4 segundos?

Cierra la práctica explicando por qué un replay perfecto de un fallo **no** demuestra
que un controlador nuevo lo haya corregido.
