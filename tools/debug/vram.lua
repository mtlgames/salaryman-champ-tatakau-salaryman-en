-- Log the sprite loader's VRAM allocator (EXE 0x80028F34; docs/re/graphics.md): every request, its result, and the
-- free-space bitmap before the first request of each block. Needs --debugger. Add it to a warp:
-- --script tools/debug/warp.lua --script tools/debug/vram.lua
local frame, lines = 0, 0
L.on_frame(function(n) frame = n end)
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local function half(a) local v = byte(a) + byte(a + 1) * 256; return v >= 32768 and v - 65536 or v end
local function word(a) return byte(a) + byte(a+1) * 256 + byte(a+2) * 65536 + byte(a+3) * 16777216 end
local function reg(name) return tonumber(PCSX.getRegisters().GPR.n[name]) % 0x100000000 end

L.on_exec(0x80028f34, function()
  if reg("a0") ~= 2 or lines > 6000 then return end
  lines = lines + 1
  L.log(string.format("ALLOC f%d region=%06x x=%d y=%d words=%d w=%d h=%d", frame, reg("a1"), half(reg("a1") + 8),
    half(reg("a1") + 10), half(reg("a1") + 2), half(reg("a2") + 16), half(reg("a2") + 18)))
end)
L.on_exec(0x800289c0, function()  -- a block starts: s6 = region, fp = its CDT chunk
  local r = reg("s6")
  L.log(string.format("BLOCK f%d region=%06x sprites=%d", frame, r, word(reg("s8"))))
  local n, map = half(r + 2), word(r + 12)
  for row = 0, 31 do
    local t = {}
    for i = 0, n - 1 do t[#t + 1] = string.format("%08x", word(map + 4 * (row * n + i))) end
    L.log(string.format("MAP %02d %s", row, table.concat(t, " ")))
  end
end)
