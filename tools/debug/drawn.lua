-- Log which sprites are on screen at every screenshot: "BLOCK <fingerprint> <count>" once per loaded sprite block and
-- "DRAWN <frame> <fingerprint>:<sprite>@<x>@<y>,.. .." per shot (corner on screen; no @ when an overlay draws a sprite
-- itself). tools/gfxcover.py turns the fingerprints into blocks.
-- 0x80028854 (slot, _, block) loads a block into a slot. A sprite object holds its slot at 0x6C, sprite at 0x6E, place at
-- 0x10 and 0x14, the sprite's corner at 0x38 and its draw handler (table 0x800473D8) at 0x0C; the handler gets the object.
-- Overlays that build their own primitives fetch the sprite's record from 0x800296F4 (slot, sprite).
local function regs() return PCSX.getRegisters().GPR.n end
local function word(m, o) return m[o] + m[o+1] * 256 + m[o+2] * 65536 + m[o+3] * 16777216 end
local function half(m, o) local v = m[o] + m[o+1] * 256; return v < 32768 and v or v - 65536 end

-- Same sum as gfxcover.py:fingerprint(): the CDT chunk's count and its records' first 8 bytes (size and corner).
local function fingerprint(at)
  local m, pos = PCSX.getMemPtr(), at
  for _ = 1, 12 do
    local offset, size = word(m, pos + 8), word(m, pos + 12)
    if m[pos] == 0x43 and m[pos+1] == 0x44 and m[pos+2] == 0x54 then
      local data = at + offset
      local count = word(m, data)
      local sum = count
      for i = 0, count - 1 do
        for k = 0, 7 do sum = (sum * 33 + m[data + 16 + 80 * i + k]) % 2147483647 end
      end
      return string.format("%08x", sum), count
    end
    pos = at + offset + size
  end
  return "none", 0
end

local blocks, seen, known = {}, {}, {}
DRAWN_COUNT, DRAWN_ALIAS = {}, {}  -- for swap.lua: slot -> sprites in its block; "slot sprite" -> sprite shown instead
local function note(slot, sprite, place)
  local block = blocks[slot]
  if not block or sprite < 0 then return end
  seen[block] = seen[block] or {}
  local old = seen[block][sprite]
  if place or not old or old[1] < L.frame - 3 then seen[block][sprite] = { L.frame, place or "" } end
end
L.on_exec(0x80028854, function()
  local n = regs()
  local id, count = fingerprint(tonumber(n.a2) % 0x200000)
  blocks[tonumber(n.a0)] = id
  DRAWN_COUNT[tonumber(n.a0)] = count
  if not known[id] then known[id] = true; L.log("BLOCK " .. id .. " " .. count) end
end)
L.on_exec(0x800296F4, function()
  local n = regs()
  if tonumber(n.ra) % 0x200000 >= 0x50000 then note(tonumber(n.a0), tonumber(n.a1)) end  -- called by an overlay
end)
for _, handler in ipairs({ 0x1CCD4, 0x1CF3C, 0x1D094, 0x1D4C4, 0x1D93C, 0x1DCE8, 0x1E0DC, 0x1E2E8 }) do
  L.on_exec(0x80000000 + handler, function()
    local m, o = PCSX.getMemPtr(), tonumber(regs().a0) % 0x200000
    local x, y = half(m, o + 0x10), half(m, o + 0x14)
    if math.floor(m[o + 9] / 16) % 2 == 0 then x, y = x + half(m, o + 0x38), y + half(m, o + 0x3A) end
    local slot, sprite = half(m, o + 0x6C), half(m, o + 0x6E)
    note(slot, DRAWN_ALIAS[slot .. " " .. sprite] or sprite, "@" .. x .. "@" .. y)
  end)
end
L.on_frame(function(f)
  if (SHOT_EVERY or 0) == 0 or f % SHOT_EVERY ~= 0 then return end
  local out = {}
  for block, sprites in pairs(seen) do
    local list = {}
    for i, last in pairs(sprites) do
      if last[1] >= f - 3 then list[#list + 1] = i end
    end
    table.sort(list)
    for k, i in ipairs(list) do list[k] = i .. sprites[i][2] end
    if #list > 0 then out[#out + 1] = block .. ":" .. table.concat(list, ",") end
  end
  if #out > 0 then L.log("DRAWN " .. f .. " " .. table.concat(out, " ")) end
end)
