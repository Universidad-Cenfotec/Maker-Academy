# code.py - Sumobot CenfoBot (IdeaBoard + CircuitPython)
# Reconstruido a partir de la guía "¿Cómo piensa mi Sumobot?"
# Código original: Tomás de Camino Beck
# Repositorio: github.com/Universidad-Cenfotec/Sumobot

# ---------------------------------------------------------------
# 1. Importar las librerías
# ---------------------------------------------------------------
import board                      # nombres de los pines de la placa (IO25, IO36...)
import keypad                     # leer el botón BOOT
from ideaboard import IdeaBoard   # controlar motores, LED y entradas analógicas
from time import sleep            # pausar el programa unos segundos
from hcsr04 import HCSR04         # sensor ultrasónico
import random                     # números al azar

# ---------------------------------------------------------------
# 2. Configurar sensores y botón
# ---------------------------------------------------------------
sonar = HCSR04(board.IO25, board.IO26)   # ultrasónico: TRIG en IO25, ECHO en IO26
ib = IdeaBoard()                         # objeto para controlar la placa
keys = keypad.Keys((board.IO0,), value_when_pressed=False, pull=True)  # botón BOOT

sen1 = ib.AnalogIn(board.IO36)   # adelante izquierdo
sen2 = ib.AnalogIn(board.IO39)   # adelante derecho
sen3 = ib.AnalogIn(board.IO34)   # atrás izquierdo
sen4 = ib.AnalogIn(board.IO35)   # atrás derecho
infrarrojos = [sen1, sen2, sen3, sen4]   # lista para recorrerlos fácil


# ---------------------------------------------------------------
# 3. Leer el piso: 4 sensores = 1 número
# ---------------------------------------------------------------
def leer_sensores(infrarrojos, valor_critico=10000):
    # 0-blanco, 1-negro según el comentario original; revisa con tu robot
    return [int(sen.value < valor_critico) for sen in infrarrojos]  # ej: [0, 0, 1, 0]


def arreglo_a_entero(bits):  # convierte [0,0,1,0] -> 2 (binario a decimal)
    valor = 0
    for bit in bits:
        valor = (valor << 1) | bit
    return valor


def line_status(infrarrojos, valor_critico=10000):
    return arreglo_a_entero(leer_sensores(infrarrojos, valor_critico))


# ---------------------------------------------------------------
# 4. Moverse: las funciones de movimiento
#    throttle va de -1 (atrás a tope) a 1 (adelante a tope)
# ---------------------------------------------------------------
def forward(t, speed):  # t = segundos, speed = 0 a 1
    ib.pixel = (0, 255, 0)          # LED verde
    ib.motor_1.throttle = speed
    ib.motor_2.throttle = speed
    sleep(t)                        # deja los motores así durante t segundos


def backward(t, speed):
    ib.pixel = (150, 255, 0)        # LED verde-amarillo
    ib.motor_1.throttle = -speed
    ib.motor_2.throttle = -speed
    sleep(t)


def left(t, speed):
    ib.pixel = (0, 0, 120)          # LED azul oscuro
    ib.motor_1.throttle = -speed
    ib.motor_2.throttle = speed
    sleep(t)


def right(t, speed):
    ib.pixel = (0, 0, 120)          # LED azul oscuro
    ib.motor_1.throttle = speed
    ib.motor_2.throttle = -speed
    sleep(t)


def stop():
    ib.pixel = (0, 0, 0)            # LED apagado
    ib.motor_1.throttle = 0
    ib.motor_2.throttle = 0


def randomTurn(t, speed):
    ib.pixel = (255, 0, 0)          # LED rojo
    dir = random.choice([-1, 1])    # -1 o 1 al azar
    ib.motor_1.throttle = dir * -speed   # el signo decide hacia qué lado gira
    ib.motor_2.throttle = dir * speed
    sleep(t)


def wiggle(t, n, speed):
    # Se "menea" izquierda-derecha n veces (para intentar levantar al rival)
    ib.pixel = (0, 0, 255)          # LED azul
    for i in range(n):
        ib.motor_1.throttle = -speed
        ib.motor_2.throttle = speed
        sleep(t)
        ib.motor_1.throttle = speed
        ib.motor_2.throttle = -speed
        sleep(t)


def wiggle_forward(t, n, speed):
    # Se menea pero avanzando un poco en cada vuelta
    ib.pixel = (0, 0, 255)          # LED azul
    for i in range(n):
        ib.motor_1.throttle = 0
        ib.motor_2.throttle = speed
        sleep(t)
        ib.motor_1.throttle = speed
        ib.motor_2.throttle = 0
        sleep(t)


def on_white(th):
    # Devuelve True si algún sensor toca el borde (herramienta para tu estrategia)
    return line_status(infrarrojos, th) != 0


# ---------------------------------------------------------------
# 5. Decidir: funciones "inteligentes"
# ---------------------------------------------------------------
def forwardCheck(t, speed, th):
    # Atacar sin salirse del dojo
    d = int(t / 0.01)                         # cuántas veces revisar el piso
    for i in range(d):
        status = line_status(infrarrojos, th)  # número de 0 a 15
        if status == 0:
            forward(0.1, speed)                # todo bien: seguir empujando
        elif status >= 1 and status <= 3:
            wiggle_forward(0.1, 4, 1)          # borde atrás: escapar hacia adelante
        else:
            stop()
            sleep(0.3)                         # borde adelante: frenar,
            backward(1, 0.3)                   # retroceder
            randomTurn(1, 0.3)                 # y girar a un lado al azar


def lookForward():
    # Se detiene y mide la distancia en cm (-1 si no detecta nada)
    stop()
    dist = sonar.dist_cm()
    sleep(0.2)
    return dist


def scan():
    # Gira a la izquierda (máx. 10 veces) hasta ver algo a menos de 30 cm
    count = 0
    dist = lookForward()
    while count < 10 and (dist > 30 or dist == -1):
        left(0.2, 0.2)
        count += 1
        dist = lookForward()
    stop()
    return count < 10


def esperar_boton():
    # Quieto con LED naranja hasta que suelten el botón BOOT
    ib.pixel = (255, 100, 0)                  # LED naranja = esperando
    while True:
        event = keys.events.get()
        if event and event.released:          # ¿soltaron el botón BOOT?
            ib.pixel = (0, 255, 0)
            sleep(0.2)
            ib.pixel = (0, 0, 0)
            return                            # sale y el robot arranca


# ---------------------------------------------------------------
# 6. Programa principal
# ---------------------------------------------------------------
th = 2950           # umbral de los sensores IR (calíbralo en tu dojo)
stop()              # motores apagados
esperar_boton()     # espera la señal de inicio

while True:         # se repite para siempre
    distancia = sonar.dist_cm()
    if distancia > -1 and distancia < 30:
        right(0.1, 0.2)           # pequeño ajuste
        forwardCheck(0.2, 1, th)  # ¡ATACAR!
        stop()
        sleep(0.3)
    else:
        stop()
        sleep(0.3)
        right(0.2, 0.5)           # girar buscando
        stop()
