# viewer.py -- visor en vivo para el video demo (se ejecuta en la PC)
# Uso:  py viewer.py COM6
# Requiere: pip install pyserial matplotlib
# Muestra la amplitud de Goertzel de cada tono por ventana, sus umbrales (lineas punteadas),
# cuantas ventanas consecutivas validas lleva y el comando confirmado.
import sys, collections, serial
import matplotlib.pyplot as plt

port = sys.argv[1]
s = serial.Serial(port, 115200, timeout=0.05)
s.write(b's')                      # orden al Pico: calibrar silencio y empezar (no hables ~3 s)

NCONS = 5                          # debe coincidir con NCONS del firmware
N = 200                            # ventanas visibles (~6 s)
A1 = collections.deque([0.0] * N, maxlen=N)
A2 = collections.deque([0.0] * N, maxlen=N)

plt.ion()
fig, ax = plt.subplots(figsize=(10, 5))
l1, = ax.plot(range(N), list(A1), label="800 Hz (campo 1)")
l2, = ax.plot(range(N), list(A2), label="1100 Hz (campo 2)")
t1 = ax.axhline(0, ls="--", color="C0")
t2 = ax.axhline(0, ls="--", color="C1")
ax.set_xlabel("ventanas de Goertzel (30 ms cada una)")
ax.set_ylabel("amplitud [cuentas]")
ax.legend(loc="upper left")
ax.grid(True)

estado = "calibrando: silencio total..."
nombres = {0: "nada", 1: "TONO 1", 2: "TONO 2", 3: "AMBIGUO"}
n = 0
while True:
    line = s.readline().decode(errors="ignore").strip()
    if not line:
        plt.pause(0.001)
        continue
    if line.startswith("#"):
        print(line)                # config, piso, umbrales y comandos quedan en la consola
        if "COMANDO" in line:
            estado = line[2:]
        elif "DETECTANDO" in line:
            estado = "detectando"
        continue
    p = line.split(",")
    if p[0] != "D" or len(p) < 11:
        continue
    a1, a2, th1, th2 = float(p[2]), float(p[3]), float(p[4]), float(p[5])
    cand, cnt, conf = int(p[6]), int(p[7]), int(p[8])
    A1.append(a1)
    A2.append(a2)
    n += 1
    if n % 3 == 0:                 # redibuja cada 3 ventanas para no frenar la lectura
        l1.set_ydata(list(A1))
        l2.set_ydata(list(A2))
        t1.set_ydata([th1, th1])
        t2.set_ydata([th2, th2])
        ax.set_ylim(0, max(max(A1), max(A2), th1, th2) * 1.2 + 1)
        ax.set_title(f"ventana: {nombres.get(cand, '?')} | consecutivas {cnt}/{NCONS} | "
                     f"confirmado: {conf}\n{estado}   (overruns={p[9]}, fifo_ovf={p[10]})")
        plt.pause(0.001)