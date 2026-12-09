from scapy.utils import rdpcap
from scapy.layers.bluetooth4LE import BTLE
from scapy.layers.bluetooth import L2CAP_Hdr, ATT_Hdr

ACCESS_ADDR = 0xab9a27f0
HANDLE = 0x000f

chunks = {}

for pkt in rdpcap("capture-4.pcap"):
    if not (pkt.haslayer(BTLE) and pkt.haslayer(L2CAP_Hdr) and pkt.haslayer(ATT_Hdr)):
        continue
    if pkt[BTLE].access_addr != ACCESS_ADDR:
        continue

    att = bytes(pkt[ATT_Hdr])[:pkt[L2CAP_Hdr].len]
    if len(att) < 5 or att[0] != 0x1b:
        continue

    handle = int.from_bytes(att[1:3], "little")
    if handle != HANDLE:
        continue

    value = att[3:]
    seq = int.from_bytes(value[:2], "little")
    text = value[2:]
    chunks[seq] = text

print(f"Unique fragments found: {len(chunks)}")
log = b"".join(chunks[s] for s in sorted(chunks))
print(log.decode("utf-8", errors="replace"))