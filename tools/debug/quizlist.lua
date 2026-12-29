-- Make the quiz ask chosen questions, one after another (tools/quiztour.py). Load it after warp.lua, SCENE='quiz'.
--   ITEMS = "q12 q13 g2,19,5,1,3": q<bank question 0..235>; g<variant 0..3>,<wins>,<rank 0..72>,<players with that rank>,
--   <winners> (both as masks 1..7) for the questions the game builds from the finished games.
-- The first item is the training round, where only a bank question can be asked. The last item is repeated.
-- Logs "ITEM <item>", then "DRAW <frame>", the six strings handed to the text drawing as "ROW <n> <hex bytes>", and
-- "TEXT <address>" for each string of a bank question. textread.lua logs the digits, winners, ranks and templates.
local OVERLAY = 0x8e220054  -- the quiz overlay's word at 0x8006C7C0
local BANK, RECORD, FIELD = 0x7B8BC, 186, 31
local m = PCSX.getMemPtr()
local function gpr() return PCSX.getRegisters().GPR.n end
local function word(a) return m[a] + m[a+1] * 256 + m[a+2] * 65536 + m[a+3] * 16777216 end
local function put(a, v) for i = 0, 3 do m[a + i] = math.floor(v / 256^i) % 256 end end
local function quiz() return word(0x6C7C0) == OVERLAY end

local items, at, item = {}, 0, nil
for s in ITEMS:gmatch("%S+") do items[#items + 1] = s end
local function advance()
  at = math.min(at + 1, #items)
  item = items[at]
  L.log("ITEM " .. item)
end
local function bank() gpr().v1 = 3 * tonumber(item:sub(2)) end  -- the code computes 186 * id from it

L.on_exec(0x8006db14, function() if quiz() then advance(); bank() end end)
L.on_exec(0x8006c7c0, function()
  if not quiz() then return end
  advance()
  put(tonumber(gpr().s1) % 0x200000 + 0x54, item:sub(1, 1) == "g" and 1 or 0)
end)
L.on_exec(0x8006c848, function() if quiz() then bank() end end)
L.on_exec(0x8006cd2c, function()
  if not quiz() or item:sub(1, 1) ~= "g" then return end
  local v = {}
  for n in item:gmatch("%d+") do v[#v + 1] = tonumber(n) end
  local r = gpr()
  r.v1, r.s3, r.s4, r.s5, r.s7 = v[1], v[2], v[3], v[4], v[5]
end)
L.on_exec(0x80070664, function()
  if not quiz() or not item then return end
  local a = tonumber(gpr().a0) % 0x200000
  L.log("DRAW " .. L.frame)
  for row = 0, 5 do
    local s = ""
    for i = 0, FIELD - 1 do
      local c = m[a + FIELD * row + i]
      if c == 0 then break end
      s = s .. string.format("%02x", c)
    end
    L.log("ROW " .. row .. " " .. s)
    if a >= BANK and (a - BANK) % RECORD == 0 then L.log(string.format("TEXT %x", a + FIELD * row)) end
  end
end)
