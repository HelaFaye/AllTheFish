#!/usr/bin/env python3
"""Run the pinned ESP-IDF SPI-slave driver runtime test on the pinned S3 QEMU model.

The firmware is built from the pinned qemu_esp32 exi-slave project with its main.c replaced
by AllTheFish' runtime test. The QEMU EXI-host is a test-side GP-SPI master, not a GameCube
EXI controller. This runner checks the real ESP-IDF driver's queue/result behavior in that
emulated firmware and records all output; it makes no physical-timing claim.
"""
import argparse
import os
from pathlib import Path
import re
import socket
import sys
import time


class ExiHost:
    def __init__(self, socket_path, timeout=60):
        end = time.time() + timeout
        last_error = None
        while time.time() < end:
            sock = None
            try:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.settimeout(30)
                sock.connect(socket_path)
                self.sock = sock
                self.stream = self.sock.makefile("rw", buffering=1)
                break
            except OSError as exc:
                last_error = exc
                if sock is not None:
                    sock.close()
                time.sleep(0.2)
        else:
            raise TimeoutError(f"could not connect to QEMU EXI-host socket: {last_error}")

    def ask(self, command):
        self.stream.write(command + "\n")
        self.stream.flush()
        response = self.stream.readline()
        if not response:
            raise RuntimeError("QEMU EXI-host closed the socket")
        return response.strip()

    def xfer(self, hz, payload):
        fields = self.ask(f"xfer {hz} {bytes(payload).hex()}").split()
        if len(fields) < 4 or fields[0] != "ok":
            raise RuntimeError(f"unexpected xfer response: {fields!r}")
        return fields[1] == "1", bytes.fromhex(fields[2]), int(fields[3][2:])

    def int_level(self):
        fields = self.ask("int").split()
        if len(fields) != 2 or fields[0] != "int":
            raise RuntimeError(f"unexpected INT response: {fields!r}")
        return int(fields[1])

    def waitint(self, level, timeout_ns):
        fields = self.ask(f"waitint {level} {timeout_ns}").split()
        if fields and fields[0] == "int":
            return True
        if fields and fields[0] == "timeout":
            return False
        raise RuntimeError(f"unexpected waitint response: {fields!r}")

    def close(self):
        try:
            self.stream.close()
        finally:
            self.sock.close()


def wait_marker(node, name, occurrence, timeout=120):
    pattern = rf"runtime: {re.escape(name)}"
    if node.wait_for(pattern, timeout=timeout, after=occurrence) is None:
        raise RuntimeError(
            f"firmware did not report {name!r} on boot cycle {occurrence + 1}\n"
            f"UART tail:\n{node.log()[-6000:]}\nQEMU tail:\n{node.qemu_output()[-3000:]}"
        )


# trans_len reported for the 16-bit partial transfer, per boot cycle. ESP-IDF documents 16, and
# the pinned qemu_esp32 (patch 0046) reports it; the firmware fails on anything else.
PARTIAL_OBSERVATIONS = []
# (waits, retries) per boot: times the firmware held a console line until ESP-IDF's USB-Serial-JTAG
# connection monitor saw the host again after late, replayed ticks (see rt_printf() in driver_runtime_main.c).
CONSOLE_WAITS = []


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def transfer(host, hz, name, tx, expected_rx):
    armed, received, _virtual_ns = host.xfer(hz, tx)
    require(armed, f"{name}: slave was not armed")
    require(received == expected_rx,
            f"{name}: MISO mismatch: expected {expected_rx.hex()}, got {received.hex()}")


def run_cycle(node, host, hz, cycle):
    wait_marker(node, "DMA_DESCRIPTOR_CAPACITY_REJECT_PASS", cycle)
    wait_marker(node, "QUEUE_FULL_TIMEOUT_PASS", cycle)
    wait_marker(node, "EMPTY_RESULT_TIMEOUT_PASS", cycle)
    wait_marker(node, "RX_BUFFER_OWNERSHIP_PASS", cycle)
    wait_marker(node, "READY", cycle)
    require(host.waitint(0, 20_000_000), f"cycle {cycle + 1}: initial A ready did not assert")
    transfer(host, hz, "A full transfer", bytes.fromhex("11 12 13 14"),
             bytes.fromhex("a1 a2 a3 a4"))
    wait_marker(node, "A_PASS", cycle)
    wait_marker(node, "B_TIMEOUT_PASS", cycle)

    transfer(host, hz, "B partial transfer", bytes.fromhex("21 22"),
             bytes.fromhex("b1 b2"))
    wait_marker(node, "PARTIAL_TRANS_LEN_PASS", cycle)
    observed = re.findall(r"runtime: PARTIAL_TRANS_LEN observed=(\d+) contract=16 "
                          r"qemu_model_limitation=(yes|no)", node.log())
    require(len(observed) > cycle, f"cycle {cycle + 1}: partial trans_len observation missing")
    PARTIAL_OBSERVATIONS.append(int(observed[cycle][0]))
    require(PARTIAL_OBSERVATIONS[-1] == 16,
            f"cycle {cycle + 1}: partial trans_len {PARTIAL_OBSERVATIONS[-1]}, ESP-IDF contract 16")
    wait_marker(node, "B_DONE_STUCK_LOW", cycle)
    require(host.int_level() == 0, f"cycle {cycle + 1}: INT did not remain low after B")
    require(not host.waitint(1, 1_000_000),
            f"cycle {cycle + 1}: expected stuck-low INT to time out")

    wait_marker(node, "READY_RELEASED", cycle)
    require(host.int_level() == 1, f"cycle {cycle + 1}: INT did not release high")
    require(not host.waitint(0, 1_000_000),
            f"cycle {cycle + 1}: C unexpectedly asserted missing-ready INT")
    wait_marker(node, "MISSING_READY_TIMEOUT_PASS", cycle)

    transfer(host, hz, "C transfer without ready", bytes.fromhex("31 32 33 34"),
             bytes.fromhex("c1 c2 c3 c4"))
    wait_marker(node, "C_PASS", cycle)
    wait_marker(node, "DRIVER_REINIT_READY", cycle)
    require(host.waitint(0, 20_000_000),
            f"cycle {cycle + 1}: reinitialized driver did not assert ready for D")
    transfer(host, hz, "D transfer after driver free/re-init",
             bytes.fromhex("41 42 43 44"), bytes.fromhex("d1 d2 d3 d4"))
    wait_marker(node, "D_PASS", cycle)
    waits = re.findall(r"runtime: CONSOLE_RECONNECT_WAITS (\d+) retries=(\d+)", node.log())
    require(len(waits) > cycle, f"cycle {cycle + 1}: console reconnect count missing")
    CONSOLE_WAITS.append((int(waits[cycle][0]), int(waits[cycle][1])))
    wait_marker(node, "PASS", cycle)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flash", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--qemu-firmware", required=True, type=Path)
    parser.add_argument("--hz", type=int, default=1_000_000)
    args = parser.parse_args()

    firmware_dir = args.qemu_firmware.resolve()
    qemu_binary = os.environ.get("QEMU_XTENSA")
    if not qemu_binary or not Path(qemu_binary).is_file():
        raise RuntimeError("QEMU_XTENSA must point to the pinned qemu-system-xtensa binary")
    if not args.flash.is_file():
        raise FileNotFoundError(args.flash)
    sys.path.insert(0, str(firmware_dir))
    from boards import boot  # imported only after the pinned firmware helper is selected

    args.work.mkdir(parents=True, exist_ok=True)
    socket_path = (args.work / "exi.sock").resolve()
    if socket_path.exists():
        socket_path.unlink()

    extra = [
        "-chardev", f"socket,id=exi,path={socket_path},server=on,wait=off",
        "-device", "esp32s3.exi-host,chardev=exi,spi=2,int-pin=14",
        "-icount", "shift=7,sleep=off",
    ]
    node = None
    host = None
    result_path = args.work / "result.txt"
    try:
        node = boot("esp32s3-supermini", str(args.flash), str(args.work),
                    name="sp2-driver-runtime", extra=extra)
        host = ExiHost(str(socket_path))
        run_cycle(node, host, args.hz, 0)

        # A real machine reset must discard all queued driver state and boot a clean app.
        node.qmp("system_reset")
        run_cycle(node, host, args.hz, 1)

        result = (
            "PASS: ESP-IDF v6.1.1 SPI-slave queue/timeout/ownership/partial-transfer/ready/"
            "driver-reinit/reset-rearm runtime contracts passed on two QEMU boots.\n"
            "The EXI-host is a test-side GP-SPI master. This is emulated software evidence, "
            "not a physical GameCube or electrical timing qualification.\n"
            f"Partial transfer trans_len per boot: {PARTIAL_OBSERVATIONS} bits "
            "(ESP-IDF contract 16, required; real ESP32-S3 short-transfer behaviour unmeasured).\n"
            f"Console reconnect waits/retries per boot: {CONSOLE_WAITS} "
            "(USB-Serial-JTAG connection monitor after late ticks; see driver_runtime_main.c).\n"
        )
        result_path.write_text(result, encoding="utf-8")
        print(result, end="")
        return 0
    except Exception as exc:
        result = f"FAIL: {type(exc).__name__}: {exc}\n"
        result_path.write_text(result, encoding="utf-8")
        print(result, file=sys.stderr, end="")
        if node is not None:
            print(f"UART tail:\n{node.log()[-6000:]}", file=sys.stderr)
            print(f"QEMU tail:\n{node.qemu_output()[-3000:]}", file=sys.stderr)
        return 1
    finally:
        if host is not None:
            host.close()
        if node is not None:
            node.stop()


if __name__ == "__main__":
    sys.exit(main())
