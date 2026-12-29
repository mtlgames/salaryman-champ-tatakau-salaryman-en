-- More pad presses after the ones warp.lua queued: PRESS = "320 -;6 up;40 -;6 circle" (frames, buttons).
-- NOCARD = true pulls the memory card out before the game looks for it.
for step in PRESS:gmatch("[^;]+") do
  local frames, buttons = step:match("^%s*(%d+)%s+(%S+)%s*$")
  if not frames then error("press.lua: bad step " .. step, 0) end
  L.press(buttons, tonumber(frames))
end
if NOCARD then
  PCSX.settings.emulator.Mcd1Inserted = false
  PCSX.settings.emulator.Mcd2Inserted = false
end
