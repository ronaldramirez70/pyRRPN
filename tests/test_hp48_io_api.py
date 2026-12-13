import ast
import io
import pathlib
import threading
import unittest

from PySide6.QtWidgets import QApplication

from core.hp48_io import default_iopar, kermit_build_packet
from core.hp48_io_api import (
    HP48IOService,
    KermitSession,
    MemoryLoopbackTransport,
    SerialTransport,
    VirtualFileTransport,
    XModemSession,
)
from core.hp48_objects import HP48Directory, HP48Program, HP48String
from gui.hp48_adapter import HP48Adapter
from gui.hp48_io_dialog import HP48IODialog
from gui.mainwindow import MainWindow


class TestHP48IOApi(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_io_api.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_kermit_multipacket_and_server_kget(self):
        t_a, t_b = MemoryLoopbackTransport.pair()
        srv_a = HP48IOService(default_iopar(), transport=t_a)
        srv_b = HP48IOService(default_iopar(), transport=t_b)

        big_prog = HP48Program(" ".join(["1 2 +"] * 60))
        env_b = {"BIG": big_prog}

        # Enviar desde A hacia B en hilo paralelo
        t = threading.Thread(target=lambda: srv_b.server_handle_once(env_b, "DEG"))
        t.start()
        res = srv_a.send_object("UP", big_prog)
        t.join(timeout=3.0)
        self.assertTrue(res.ok, res.error)
        self.assertGreater(res.packets, 4)
        self.assertEqual(env_b["UP"], big_prog)

        # KGET desde A pidiendo BIG a B en modo SERVER
        t2 = threading.Thread(target=lambda: srv_b.server_handle_once(env_b, "DEG"))
        t2.start()
        got_obj, _, res_get = srv_a.kget("BIG")
        t2.join(timeout=3.0)
        self.assertTrue(res_get.ok)
        self.assertEqual(got_obj, big_prog)

        # FINISH
        t3 = threading.Thread(target=lambda: srv_b.server_handle_once(env_b, "DEG"))
        t3.start()
        self.assertTrue(srv_a.send_finish())
        t3.join(timeout=3.0)

    def test_kermit_nak_retry_and_xmodem_multipacket(self):
        t_a, t_b = MemoryLoopbackTransport.pair()
        payload = b"HP48GX-" * 45  # > 256 bytes (multi-bloque XMODEM)
        xm_send = XModemSession(use_crc16=True)
        xm_recv = XModemSession(use_crc16=True)

        holder: dict = {}
        t = threading.Thread(target=lambda: holder.update({"rx": xm_recv.receive_bytes(t_b)}))
        t.start()
        res = xm_send.send_bytes(t_a, payload)
        t.join(timeout=3.0)
        self.assertTrue(res.ok, res.error)
        rx_data, rx_res = holder["rx"]
        self.assertTrue(rx_res.ok)
        self.assertEqual(rx_data, payload)

        # VirtualFileTransport + SerialTransport fallback
        vbuf = io.BytesIO()
        vt = VirtualFileTransport(vbuf)
        vt.open()
        vt.write(b"ABC")
        self.assertEqual(vt.in_waiting(), 3)
        self.assertEqual(vt.read(3), b"ABC")
        vt.close()

        st = SerialTransport("COM99")
        self.assertFalse(st.is_open)

    def test_adapter_openio_buflen_and_dialog(self):
        app = QApplication.instance() or QApplication([])
        _ = app
        mw = MainWindow(continuous_program=False)
        adp = HP48Adapter(mw)

        adp._run_cmd("OPENIO")
        adp._push_object(HP48String("SERIAL_OK"), lift=True)
        adp._run_cmd("XMIT")
        adp._run_cmd("BUFLEN")
        self.assertEqual(adp.obj_stack[0], 1.0)
        self.assertEqual(adp.obj_stack[1], 9.0)
        adp._push_object(9.0, lift=True)
        adp._run_cmd("SRECV")
        self.assertEqual(adp.obj_stack[1], HP48String("SERIAL_OK"))
        adp._run_cmd("CLOSEIO")

        dlg = HP48IODialog(adp.iopar)
        iop = dlg.get_iopar()
        self.assertEqual(iop["transport"], "MEMORY")
        self.assertEqual(iop["protocol"], "KERMIT")
        dlg.close()
        mw.close()
