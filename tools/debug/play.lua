-- Press buttons in a warped minigame, so a tour also shows what an idle player never sees (points, wins, reactions).
-- Load it after warp.lua (tools/tour.py --play does): PLAY = "mash" | "red" | "green" | "blue" | "slow".
--   mash: the three buttons in turn, 4 frames each; slow: the three in turn, 24 frames apart;
--   red, green, blue: that button alone, over and over.
-- Buttons on the pad: red = square, green = cross, blue = circle. The presses start after the warp's own route.
local HOLD = { mash = { 3, 1 }, slow = { 6, 18 }, red = { 3, 3 }, green = { 3, 3 }, blue = { 3, 3 } }
local KEYS = { red = { "square" }, green = { "cross" }, blue = { "circle" } }
local hold, keys = HOLD[PLAY], KEYS[PLAY] or { "square", "cross", "circle" }
if not hold then error("play.lua: PLAY=" .. tostring(PLAY), 0) end
L.press("-", 300)
for _ = 1, 2200 do
  for _, key in ipairs(keys) do
    L.press(key, hold[1])
    L.press("-", hold[2])
  end
end
