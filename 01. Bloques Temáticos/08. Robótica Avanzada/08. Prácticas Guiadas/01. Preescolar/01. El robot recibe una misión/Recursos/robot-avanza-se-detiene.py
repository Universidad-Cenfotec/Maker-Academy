import board
from ideaboard import IdeaBoard
from time import sleep

ib = IdeaBoard()

while True:
    # Avanzar
    ib.motor_1.throttle = 1
    ib.motor_2.throttle = 1
    sleep(2)

    # Parar
    ib.motor_1.throttle = 0
    ib.motor_2.throttle = 0
    sleep(1)

    # Retroceder
    ib.motor_1.throttle = -1
    ib.motor_2.throttle = -1
    sleep(2)

    # Parar antes de repetir
    ib.motor_1.throttle = 0
    ib.motor_2.throttle = 0
    sleep(1)