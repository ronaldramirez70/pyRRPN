import serial


class VFD:

    def __init__(self, port="COM3", baud=9600):

        self.last = ""

        try:
            self.ser = serial.Serial(port, baud, timeout=1)
        except:
            self.ser = None

    def write(self, l1="", l2=""):

        if not self.ser:
            return

        l1 = str(l1)[:20]
        l2 = str(l2)[:20]

        msg = f"{l1}|{l2}\n"

        if msg != self.last:
            self.ser.write(msg.encode())
            self.last = msg
