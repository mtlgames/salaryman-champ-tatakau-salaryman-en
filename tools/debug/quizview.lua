-- String viewer for the quiz (the game's only character text besides the save title): show chosen questions in the
-- game's own box. Load it after warp.lua with SCENE='quiz':
--   emu.py DISC --debugger --script tools/debug/warp.lua --script tools/debug/quizview.lua
--     --var "SCENE='quiz'" --var "QFIRST=0" --var "QLAST=235" --frames N --shot-every 50
-- Each time the quiz picks a random question (two call sites in overlay entry 165) the next id of QFIRST..QLAST is
-- used instead, and logged: "QUESTION <id> frame <n>". The question record is at 0x8007B8BC + 186 * id.

local next_q = QFIRST or 0
local frame = 0
L.on_frame(function(n) frame = n end)
local function force()
  -- other scenes load their own overlay here: act only on the quiz's instruction (sll v0, v1, 5)
  local m, pc = PCSX.getMemPtr(), PCSX.getRegisters().pc % 0x200000
  if m[pc] ~= 0x40 or m[pc + 1] ~= 0x11 or m[pc + 2] ~= 3 or m[pc + 3] ~= 0 then return end
  local r = PCSX.getRegisters().GPR.n
  local q = next_q <= (QLAST or 235) and next_q or (QLAST or 235)
  next_q = next_q + 1
  r.v1 = 3 * q  -- the code computes 186 * id as (v1 * 32 - v1) * 2
  L.log("QUESTION " .. q .. " frame " .. frame)
end
L.on_exec(0x8006c848, force)
L.on_exec(0x8006db14, force)
