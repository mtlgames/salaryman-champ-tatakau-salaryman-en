-- Debug warp: cold boot to any scene by name. Needs --debugger (exec hooks).
--   python -X utf8 tools/skillrun.py emu.py "rom/Salaryman Champ - Tatakau Salaryman (Japan).cue" --out work/qa/warp \
--     --debugger --script tools/debug/warp.lua --var "SCENE='quiz'" --frames 3200 --shot-every 100 --sheet
-- How the game is put together: docs/re/flow.md. The main mode is one list of 34 scripts (table 0x80010050) and an
-- index in the task data; the warp lets the game reach the entry screen, then swaps the index when the first
-- stage starts, so the player data and everything after it are set up by the game itself.
-- A scene is proven by the game reading that scene's art from the disc: the marker byte at SCENE_FLAG is written
-- then (scene_states.py reads it). Names: tools/debug/scenes.tsv.

local MARKER = 0x801FFFF8  -- above the initial stack pointer, never touched by the game
local function mem() return PCSX.getMemPtr() end
local function regs() return PCSX.getRegisters().GPR.n end
local function word(a) local m, o = mem(), a % 0x200000
  return m[o] + m[o+1] * 256 + m[o+2] * 65536 + m[o+3] * 16777216 end
local function setword(a, v) local m, o = mem(), a % 0x200000
  for i = 0, 3 do m[o+i] = math.floor(v / 256^i) % 256 end end

-- TATASALA.BIN entry of the k-th minigame's art: k = 0..26, five entries each from 33 (title card, sound,
-- overlay, play screen, instructions).
local GAMES = { "cooking", "stairs", "running", "street", "train", "phone", "umeda", "rhythm", "handshake",
  "stamping", "daruma", "worldmap", "phrases", "checkup", "virus", "money", "cliff", "dash", "speech", "color",
  "pouring", "curry", "complaints", "bar", "karaoke", "milk", "quiz" }

local function script_entries(i)  -- archive entries loaded by script i, in order
  local hdr = word(0x80010050 + 4 * i)
  if hdr == 0xFFFFFFFF then return {} end
  local a, out = word(hdr % 0x20000000 + 0x80000000), {}
  local size = { [0] = 1, 3, 3, 2, 2, 4, 1, 1, 3, 3, 2, 2, 2 }
  for _ = 1, 40 do
    local op = word(a % 0x200000 + 0x80000000)
    if op > 12 or op == 0 or op == 7 or op == 10 then break end
    if op == 2 or op == 3 then out[#out + 1] = word((a + 4) % 0x200000 + 0x80000000) end
    a = a + 4 * size[op]
  end
  return out
end
-- Pad presses after the cold boot, as {buttons, frames}. TITLE: Start skips the movie. GAME: Start on the title,
-- Start on GAME START, circle on the entry screen. OPTIONS: down on the title menu, then circle.
local TITLE = { { "-", 900 }, { "start", 6 } }
local function after(base, ...)
  local out = {}
  for _, p in ipairs(base) do out[#out + 1] = p end
  for _, p in ipairs({ ... }) do out[#out + 1] = p end
  return out
end
local MENU = after(TITLE, { "-", 400 }, { "start", 6 })
local GAME = after(MENU, { "-", 200 }, { "circle", 6 })
local OPTIONS = after(MENU, { "-", 100 }, { "down", 6 }, { "-", 60 }, { "circle", 6 }, { "-", 200 })
local function options_row(row, ...)  -- cursor down `row` times, circle
  local out = after(OPTIONS)
  for _ = 1, row do out = after(out, { "down", 6 }, { "-", 40 }) end
  return after(out, { "circle", 6 }, ...)
end

-- name -> scene. proof: the archive entry whose read proves the scene (scene_states.py also shoots the last frame).
-- entry/nth: swap the first stage for the stage script that loads this entry. script: swap it for this script
-- struct instead. press: the route (GAME by default).
local SCENES = {}
for k, name in ipairs(GAMES) do SCENES[name] = { entry = 33 + 5 * (k - 1), proof = 36 + 5 * (k - 1) } end
SCENES.entry_screen = { proof = 32 }
SCENES.progress1 = { entry = 17, nth = 1, proof = 17 }
SCENES.progress2 = { entry = 17, nth = 2, proof = 17 }
SCENES.progress3 = { entry = 17, nth = 3, proof = 17 }
SCENES.final_result = { entry = 19, proof = 19 }
SCENES.ending = { entry = 23, proof = 24 }
SCENES.name_entry = { script = 0x450b0, proof = 26 }
SCENES.ranking = { script = 0x450b8, proof = 28 }
SCENES.game_over = { script = 0x450c0, proof = 21 }
-- no warp: the entry screen, then an idle player loses two lives (results with CONTINUE?)
SCENES.results_lost = { proof = 38 }
SCENES.title = { proof = 9, press = TITLE }
SCENES.menu = { proof = 9, press = MENU }
SCENES.options = { proof = 30, press = OPTIONS }
SCENES.options_controller = { proof = 30, press = options_row(3) }
SCENES.options_card = { proof = 30, press = options_row(4) }
SCENES.options_load = { proof = 30, press = options_row(4, { "-", 100 }, { "circle", 6 }) }
SCENES.options_save = { proof = 30, press = options_row(4, { "-", 100 }, { "down", 6 }, { "-", 40 }, { "circle", 6 }) }
-- attract loop: idle on the title
SCENES.attract_games = { proof = 15, press = TITLE }
SCENES.attract_rank_up = { proof = 11, press = TITLE }
SCENES.attract_rank_down = { proof = 13, press = TITLE }

local scene = SCENE and SCENE ~= "" and SCENES[SCENE]
if SCENE and SCENE ~= "" and not scene then error("warp.lua: no scene " .. tostring(SCENE), 0) end
local swaps = scene and (scene.entry or scene.script)

local warped, frame, stage = false, 0, -1
local function stage_index()
  local nth = scene.nth or 1
  for i = 0, 33 do
    for _, e in ipairs(script_entries(i)) do
      if e == scene.entry then
        nth = nth - 1
        if nth == 0 then return i end
        break
      end
    end
  end
  error("warp.lua: no script loads entry " .. scene.entry, 0)
end

local function proven(why)
  if SCENE_FLAG then mem()[SCENE_FLAG % 0x200000] = SCENE_VAL end
  L.log("SCENE_OK " .. SCENE .. " frame " .. frame .. " (" .. why .. ")")
end

if scene then
  for _, p in ipairs(scene.press or GAME) do L.press(p[1], p[2]) end
  -- 0x80014514: v0 = stage index, about to start the stage script (s0 = the task data holding it at +4)
  L.on_exec(0x80014514, function()
    local r = regs()
    stage = tonumber(r.v0)
    L.log("STAGE " .. stage .. " frame " .. frame)
    if not warped and stage == 1 and scene.entry then
      local to = stage_index()
      r.v0 = to
      setword(tonumber(r.s0) + 4, to)
      warped = true
      L.log("WARP " .. SCENE .. " -> stage " .. to)
    end
  end)
  -- 0x80014530: about to start the script struct in a2
  L.on_exec(0x80014530, function()
    if not warped and stage == 1 and scene.script then
      regs().a2 = scene.script
      warped = true
      L.log(string.format("WARP %s -> script %05x", SCENE, scene.script))
    end
  end)
  -- 0x800203d4(path, size, offset, ..): an archive read; the table of (offset, size) is at 0x800553E8
  L.on_exec(0x800203d4, function()
    local off = tonumber(regs().a2)
    -- the first read is the table itself (offset 0, table still empty): not a proof
    if off ~= 0 and (warped or not swaps) and word(0x800553e8 + 8 * scene.proof) == off then
      proven("entry " .. scene.proof)
    end
  end)
end
L.on_frame(function(n) frame = n end)
