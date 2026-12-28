"""dis.py ADDR_HEX COUNT [FILE BASE_HEX FILEOFF] : compact MIPS listing."""
import sys
import capstone

a = int(sys.argv[1], 16)
n = int(sys.argv[2])
if len(sys.argv) > 3:
    data = open(sys.argv[3], "rb").read()
    base = int(sys.argv[4], 16)
else:
    data = open("work/disc/tree/SLPM_868.20", "rb").read()[0x800:]
    base = 0x80010000
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
md.skipdata = True
off = a - base
for i in md.disasm(data[off:off + 4 * n], a):
    print(f"{i.address & 0xffffff:x} {i.mnemonic} {i.op_str.replace('$', '')}")
