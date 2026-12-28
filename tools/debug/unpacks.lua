-- Log every archive read (entry, destination, size) and every decompression (source, unpacked size, destination,
-- caller). Needs --debugger. Add it to a warp: --script tools/debug/warp.lua --script tools/debug/unpacks.lua
local count = 0
L.on_frame(function(n) count = n end)
local function word(a) local m, o = PCSX.getMemPtr(), a % 0x200000
  return m[o] + m[o+1] * 256 + m[o+2] * 65536 + m[o+3] * 16777216 end
local function reg(name) return tonumber(PCSX.getRegisters().GPR.n[name]) % 0x100000000 end
L.on_exec(0x800203d4, function()
  local off = reg("a2")
  for i = 0, 192 do
    if off ~= 0 and word(0x800553e8 + 8 * i) == off then
      -- a1 = byte count; the destination is the fifth argument, on the stack
      L.log(string.format("READ f%d entry %d dst=%08x size=%x ra=%08x", count, i, word(reg("sp") + 16), reg("a1"),
        reg("ra")))
      return
    end
  end
end)
L.on_exec(0x8003b7b8, function()
  L.log(string.format("UNPACK f%d src=%08x size=%x dst=%08x ra=%08x", count, reg("a0"), reg("a1"), reg("a2"), reg("ra")))
end)
