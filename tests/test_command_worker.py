"""Запуск из корня проекта: python -m unittest discover tests"""
import threading
import time
import unittest

from PySide6.QtCore import QCoreApplication

from gui.command_worker import MAX_PENDING, CommandWorker

app = QCoreApplication.instance() or QCoreApplication([])


def wait(condition):
    end = time.time() + 5
    while not condition() and time.time() < end:
        app.processEvents()
        time.sleep(0.01)


class CommandWorkerTest(unittest.TestCase):
    def setUp(self):
        self.gate = threading.Event()
        self.results, self.calls = [], []
        self.worker = CommandWorker(self.handler)
        self.worker.finished.connect(self.results.append)

    def tearDown(self):
        self.gate.set()
        self.worker.shutdown()

    def handler(self, command):
        self.calls.append(command)
        self.gate.wait(5)
        if command == "boom":
            raise RuntimeError("сбой")
        return {"status": "EXECUTED", "message": command}

    def test_order_and_errors(self):
        for command in ("a", "boom", "b"):
            self.worker.submit(command)
        self.gate.set()
        wait(lambda: len(self.results) == 3)
        self.assertEqual([r.command for r in self.results], ["a", "boom", "b"])
        self.assertEqual([r.state for r in self.results],
                         ["success", "error", "success"])

    def test_data_reaches_gui(self):
        shot = {"path": "a.png", "w": 1, "h": 1}
        self.worker.handler = lambda _: {
            "status": "EXECUTED", "message": "", "intent": "take_screenshot",
            "execution": {"data": shot},
        }
        self.worker.submit("скриншот")
        wait(lambda: self.results)
        self.assertEqual(self.results[0].data, shot)
        self.assertEqual(self.results[0].intent, "take_screenshot")

    def test_cancel_pending(self):
        for command in "abc":
            self.worker.submit(command)
        self.assertEqual(self.worker.cancel_pending(), 2)
        self.gate.set()
        wait(lambda: self.results)
        self.assertEqual(self.calls, ["a"])

    def test_queue_limit(self):
        accepted = [self.worker.submit("x") for _ in range(MAX_PENDING + 2)]
        self.assertEqual(accepted.count(True), MAX_PENDING + 1)


if __name__ == "__main__":
    unittest.main()
