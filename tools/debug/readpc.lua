-- Log the PCs that read [LO, LO+LEN): first 3 hits per pc. --var LO=0x100008 [--var LEN=4]; needs --debugger.
local seen = {}
L.on_read(0x80000000 + LO, 0x80000000 + LO + (LEN or 4) - 1, function(addr)
  local pc = L.pc()
  seen[pc] = (seen[pc] or 0) + 1
  if seen[pc] <= 3 then
    local r = PCSX.getRegisters().GPR.n
    L.log(string.format("read %08x pc=%08x ra=%08x a0=%08x a1=%08x a2=%08x", addr, pc,
      tonumber(r.ra), tonumber(r.a0), tonumber(r.a1), tonumber(r.a2)))
  end
end)
