-- Log "ENTRY <n>" the first time the game reads archive entry n: tools/runs.py keeps a run on a new disc only while
-- everything it read is unchanged. Needs --debugger. "ENTRY ?" would be a read this cannot name (it voids the run).
local seen = {}
local function word(a)
  local m, o = PCSX.getMemPtr(), a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
L.on_exec(0x800203D4, function()
  local offset, found = tonumber(PCSX.getRegisters().GPR.n.a2), "?"
  if offset == 0 then found = "table" end  -- the archive's own table
  for i = 0, 192 do
    if offset ~= 0 and word(0x800553E8 + 8 * i) == offset then found = tostring(i) break end
  end
  if not seen[found] then
    seen[found] = true
    L.log("ENTRY " .. found)
  end
end)
