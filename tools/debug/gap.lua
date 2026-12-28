-- Is a RAM range unused? Fill GAP_LO..GAP_HI with a pattern at frame GAP_AT and log every frame at which a byte of it
-- first differs. Add it to a warp: --script tools/debug/warp.lua --script tools/debug/gap.lua --var GAP_LO=0x12C400
-- --var GAP_HI=0x12EE00 --var GAP_AT=720. No "GAP changed" line in the log = nobody wrote there.
local clean = true
L.on_frame(function(n)
  local m = PCSX.getMemPtr()
  if n == GAP_AT then
    for a = GAP_LO, GAP_HI - 1 do m[a] = (a * 7 + 0x5A) % 256 end
    L.log("GAP filled")
  elseif n > GAP_AT and n % 10 == 0 and clean then
    for a = GAP_LO, GAP_HI - 1 do
      if m[a] ~= (a * 7 + 0x5A) % 256 then
        L.log(string.format("GAP changed frame %d at %06x", n, a))
        clean = false
        return
      end
    end
  end
end)
