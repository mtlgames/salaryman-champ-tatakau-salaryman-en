-- Show art that needs chance or a rare situation (tools/debug/cases.tsv). Load it after warp.lua and drawn.lua.
--   SWAP = "54:25>27,26>28": in the sprite block with 54 sprites, put sprite 27 where the game puts 25, 28 for 26.
--     The sprite keeps its own size and corner, so it shows as it would, in the place of the other.
--   SEED = 3: shuffle the game's random numbers when the scene starts (state of 0x80028708: 55 words at 0x80058588).
local m = PCSX.getMemPtr()
local function regs() return PCSX.getRegisters().GPR.n end

if SWAP then
  local count, pairs_ = SWAP:match("^(%d+):(.+)$")
  local to = {}
  for a, b in pairs_:gmatch("(%d+)>(%d+)") do to[tonumber(a)] = tonumber(b) end
  local function other(slot, sprite)
    if DRAWN_COUNT[tonumber(slot)] == tonumber(count) then return to[tonumber(sprite)] end
  end
  L.on_exec(0x8001c8ac, function()  -- set up an object: a0 object, a1 slot, a2 sprite
    local n = regs()
    local new = other(n.a1, n.a2)
    if new then n.a2 = new end
  end)
  L.on_exec(0x800181e4, function() local n = regs(); local new = other(n.a0, n.s0); if new then n.s0 = new end end)
  L.on_exec(0x80040414, function() local n = regs(); local new = other(n.a0, n.a1); if new then n.a1 = new end end)
  L.on_exec(0x800296f4, function()  -- an overlay asks for a sprite's record
    local n = regs()
    if tonumber(n.ra) % 0x200000 < 0x50000 then return end
    local new = other(n.a0, n.a1)
    if new then
      DRAWN_ALIAS[tonumber(n.a0) .. " " .. tonumber(n.a1)] = new  -- its object keeps the old number
      n.a1 = new
    end
  end)
end

if SEED then
  L.on_frame(function(f)
    if f ~= 1500 then return end  -- on the entry screen, before the warp's first stage draws numbers
    for i = 0, 54 do
      local a = 0x58588 + 4 * i
      m[a] = (m[a] + 37 * SEED * (i + 1)) % 256
      m[a + 1] = (m[a + 1] + 101 * SEED + 13 * i) % 256
      m[a + 3] = (m[a + 3] + 59 * SEED * (i + 3)) % 256
    end
    L.log("SEED " .. SEED)
  end)
end
