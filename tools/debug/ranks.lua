-- Show other ranks than the ones the game would: rank r is drawn with the record of rank (r + RANKSHIFT) % 73.
-- Works on the ranking list (overlay 027), the final results (018) and both rank parades (010, 012): the rank tables of
-- docs/re/graphics.md are rotated in RAM when the scene's art is read, after its overlay. Load it after warp.lua.
local TABLES = {  -- archive entry of the art = { table, stride }
  [28] = { 0x6B880 + 0x9C, 12 }, [19] = { 0x6B880 + 0x1AF6, 10 },
  [11] = { 0x6B880 + 0x238, 12 }, [13] = { 0x6B880 + 0x21C, 12 },
}
local function word(a) local m, o = PCSX.getMemPtr(), a % 0x200000
  return m[o] + m[o+1] * 256 + m[o+2] * 65536 + m[o+3] * 16777216 end
local done = {}
L.on_exec(0x800203d4, function()
  local off = tonumber(PCSX.getRegisters().GPR.n.a2)
  for entry, t in pairs(TABLES) do
    if not done[entry] and off ~= 0 and word(0x800553e8 + 8 * entry) == off then
      done[entry] = true
      local m, base, stride, old = PCSX.getMemPtr(), t[1], t[2], {}
      for i = 0, 73 * stride - 1 do old[i] = m[base + i] end
      for r = 0, 72 do
        local from = (r + RANKSHIFT) % 73
        for i = 0, 9 do m[base + r * stride + i] = old[from * stride + i] end
      end
      L.log("RANKS shifted by " .. RANKSHIFT .. " for entry " .. entry)
    end
  end
end)
