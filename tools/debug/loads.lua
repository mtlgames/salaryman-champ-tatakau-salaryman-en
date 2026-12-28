-- Log which archive entries the game reads, and each stage script start. Needs --debugger.
local frame = 0
L.on_frame(function(n) frame = n end)
local function word(a) local m, o = PCSX.getMemPtr(), a % 0x200000
  return m[o] + m[o+1] * 256 + m[o+2] * 65536 + m[o+3] * 16777216 end
L.on_exec(0x800203d4, function()
  local off = tonumber(PCSX.getRegisters().GPR.n.a2)
  for i = 0, 192 do
    if off ~= 0 and word(0x800553e8 + 8 * i) == off then L.log(string.format("f%d entry %d", frame, i)) return end
  end
end)
L.on_exec(0x80014514, function() L.log(string.format("f%d stage %d", frame, tonumber(PCSX.getRegisters().GPR.n.v0))) end)
