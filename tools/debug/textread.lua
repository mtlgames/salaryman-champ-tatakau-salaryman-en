-- Log "TEXT <address>" the first time the game reads a byte of the string tables READ = {{lo, hi}, ..} (tools/quiztour.py).
-- GUARD = {address, word}: count reads only while that word is in RAM, because other overlays load at the same place.
local m = PCSX.getMemPtr()
local function there()
  local a, v = GUARD[1] % 0x200000, 0
  for i = 3, 0, -1 do v = v * 256 + m[a + i] end
  return v == GUARD[2]
end
local told = {}
for _, range in ipairs(READ) do
  L.on_read(range[1], range[2], function(addr)
    addr = tonumber(addr) % 0x200000
    if not told[addr] and there() then told[addr] = true; L.log(string.format("TEXT %x", addr)) end
  end)
end
