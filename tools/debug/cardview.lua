-- Open the lid so the Japanese BIOS draws the real save title.
OUT = os.getenv("CARD_OUT")
ROOT = os.getenv("CARD_ROOT")
ERRFILE = OUT .. "lua_error.txt"
FRAMES, SHOT_EVERY, SHOTS = 5400, 0, {}
MASH, STATE_EVERY, MASH_HOLD, MASH_KEY = 0, 0, 6, "cross"
SYSTEM, DEBUGGER = "psx", false
dofile(os.getenv("CARD_DRIVER"))
L.on_frame(function(n)
  if n==10 then PCSX.CDRom.openLid() end
end)
L.press("-", 3950)
L.press("circle", 18)
L.press("-", 900)
L.press("down", 10)
L.press("-", 200)
L.press("circle", 10)
