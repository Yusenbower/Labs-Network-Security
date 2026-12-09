import socket
import zlib

HOST = "0.0.0.0"
PORT = 9101

KEY = bytes.fromhex("b2ae729b15df0279df1b69")
CMD_HANDLE = 0x0043
OP = 0x01
counter = 542

def xor_bytes(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))

def build_frame(op: int, cnt: int, challenge: bytes) -> bytes:
    body = bytes([op]) + cnt.to_bytes(2, "little") + challenge
    crc = (zlib.crc32(body) & 0xFFFFFFFF).to_bytes(4, "little")
    return xor_bytes(body + crc, KEY)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(5)
    print(f"Listening on {HOST}:{PORT} (OP=0x{OP:02x}, initial counter={counter})...")

    while True:
        conn, addr = srv.accept()
        with conn:
            print(f"\n[+] Connection from {addr}")
            reader = conn.makefile("r", encoding="utf-8", errors="replace")
            line = reader.readline().strip()
            print(f"  <- {line}")

            parts = line.split()
            if len(parts) != 3 or parts[0] != "NOTIFY":
                continue

            challenge = bytes.fromhex(parts[2])
            frame = build_frame(OP, counter, challenge)
            reply = f"WRITE 0x{CMD_HANDLE:04x} {frame.hex()}\n"
            print(f"  -> {reply.strip()} (cnt={counter})")
            conn.sendall(reply.encode("utf-8"))
            counter += 1

            resp = reader.readline().strip()
            print(f"  <- {resp}")
            rparts = resp.split()
            if len(rparts) == 3:
                try:
                    st = xor_bytes(bytes.fromhex(rparts[2]), KEY)
                    st_cnt = int.from_bytes(st[1:3], "little")
                    print(f"     decrypted status: op=0x{st[0]:02x}, cnt={st_cnt}, chal={st[3:7].hex()}")
                except ValueError:
                    pass