-- Cold-boot after warp.lua, SCENE='quiz'. Trace generated questions and the input to the tile builder.
local frame = 0
L.on_frame(function(n) frame = n end)
local m = PCSX.getMemPtr()
local function word(a)
  local v = 0
  for i = 3, 0, -1 do v = v*256 + m[(a+i)%0x200000] end
  return v
end
local function write(a,v)
  for i = 0, 3 do m[(a+i)%0x200000] = math.floor(v/256^i)%256 end
end
L.on_exec(0x8006c7c0,function()
  if word(0x6c7c0) ~= 0x8e220054 then return end
  local task = tonumber(PCSX.getRegisters().GPR.n.s1)
  L.log(string.format("PICK %d mode %d index %d",frame,word(task+84),word(task+88)))
  if RESULT then
    write(task+84,1)
  end
end)
L.on_exec(0x8006cd2c,function()
  if RESULT and word(0x6c7c0) == 0x8e220054 then
    local r = PCSX.getRegisters().GPR.n
    r.v1, r.s3, r.s4 = RESULT, 19, 0
    L.log("VARIANT "..RESULT)
  end
end)
local torture = "  "
for c=32,126 do torture = torture .. string.char(c) end
L.on_exec(0x80070664,function()
  if word(0x6c7c0) ~= 0x8e220054 then return end
  local a = tonumber(PCSX.getRegisters().GPR.n.a0)%0x200000
  L.log(string.format("DRAW %d addr %x",frame,a))
  local pos = 1
  for row=0,5 do
    local s = ""
    if TORTURE then
      local width = row < 3 and 22 or 26
      for i=0,30 do m[a+31*row+i] = i < width and (torture:byte(pos+i) or 87) or 0 end
      pos = pos+width
    end
    for i=0,30 do
      local p = a+31*row+i
      if m[p]==0 then break end
      s = s .. string.char(m[p])
    end
    L.log("ROW "..row.." "..s)
  end
end)
