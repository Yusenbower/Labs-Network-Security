import zlib
from scapy.utils import rdpcap
from scapy.layers.bluetooth4LE import BTLE
from scapy.layers.bluetooth import L2CAP_Hdr, ATT_Hdr

sessions = {}
for pkt in rdpcap("capture-4.pcap"):
    if not (pkt.haslayer(BTLE) and pkt.haslayer(L2CAP_Hdr) and pkt.haslayer(ATT_Hdr)):
        continue
    aa = pkt[BTLE].access_addr
    att = bytes(pkt[ATT_Hdr])[:pkt[L2CAP_Hdr].len]
    s = sessions.setdefault(aa, {"time": float(pkt.time)})
    if att[0] == 0x0b:
        s["counter"] = int.from_bytes(att[1:3], "little")
    elif att[0] == 0x1b:
        h = int.from_bytes(att[1:3], "little")
        if h == 0x0040:
            s["challenge"] = att[3:]
        elif h == 0x0045:
            s["status"] = att[3:]
    elif att[0] == 0x12 and int.from_bytes(att[1:3], "little") == 0x0043:
        s["command"] = att[3:]

sess_list = list(sessions.values())
t0 = sess_list[0]["time"]

s0 = sess_list[0]
body0 = bytes([0x00]) + (s0["counter"] + 1).to_bytes(2, "little") + s0["challenge"]

for endian in ("little", "big"):
    crc0 = (zlib.crc32(body0) & 0xFFFFFFFF).to_bytes(4, endian)
    key = bytes(a ^ b for a, b in zip(s0["status"], body0 + crc0))

    ok = 0
    for s in sess_list:
        for field in ("command", "status"):
            pt = bytes(a ^ b for a, b in zip(s[field], key))
            expected_crc = (zlib.crc32(pt[:7]) & 0xFFFFFFFF).to_bytes(4, endian)
            if pt[7:] == expected_crc:
                ok += 1

    print(f"CRC endian={endian:6s} -> key={key.hex()} | verified={ok}/14")
    if ok == 14:
        print("\nDecryption of the 7 sessions:")
        for i, s in enumerate(sess_list, 1):
            cmd = bytes(a ^ b for a, b in zip(s["command"], key))
            st = bytes(a ^ b for a, b in zip(s["status"], key))
            c = int.from_bytes(cmd[1:3], "little")
            print(
                f"  S{i} (t=+{s['time']-t0:6.2f}s) | "
                f"cmd_op=0x{cmd[0]:02x} | st_op=0x{st[0]:02x} | "
                f"cnt={c} (0x{c:04x}) | chal={cmd[3:7].hex()}"
            )