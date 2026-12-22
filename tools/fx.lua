-- Sylve: draws the four animated textures inside Aseprite.
-- make_media.py runs this script once per palette:
--   aseprite -b --script-param root=<Sylve> --script-param key=lune
--            --script-param core=#rrggbb --script-param arm=#rrggbb --script fx.lua
--
-- Each light is one layer. It stays almost still and fades in and out through the opacity of its cels.
-- Writes Aseprite/<name>_<key>.aseprite (editable) and Media/<name>_<key>.png (sheet for the game).

local P = app.params
local FRAME = 0.20 -- seconds per frame, the same value for the four animations

-- x, y: start of the drift. dx, dy: total drift in pixels. phase: start in the loop, 0 to 1.
local FX = {
  { name = "CrestFx", w = 256, h = 128, frames = 32, columns = 4, glitter = 78, under = "Crest", lights = {
    { x = 128, y = 112, dx = 0, dy = 0, phase = 0.00, shape = "halo", peak = 0.75, low = 0.10 },
    { x = 128, y = 57, dx = 0, dy = 0, phase = 0.50, shape = "halo", peak = 0.50, low = 0.10 },
    { x = 47, y = 104, dx = 0, dy = 0, phase = 0.35, shape = "halo", peak = 0.60, low = 0.05 },
    { x = 209, y = 104, dx = 0, dy = 0, phase = 0.70, shape = "halo", peak = 0.60, low = 0.05 },
    { x = 110, y = 16, dx = -3, dy = -7, phase = 0.25, shape = "star", peak = 1.00 },
    { x = 148, y = 40, dx = 3, dy = -10, phase = 0.75, shape = "star", peak = 0.90 },
    { x = 72, y = 58, dx = -3, dy = -9, phase = 0.10, shape = "star", peak = 0.90 },
    { x = 188, y = 60, dx = 3, dy = -9, phase = 0.60, shape = "star", peak = 0.90 },
    { x = 30, y = 92, dx = -3, dy = -9, phase = 0.45, shape = "soft", peak = 0.90 },
    { x = 226, y = 92, dx = 3, dy = -9, phase = 0.95, shape = "soft", peak = 0.90 },
    { x = 128, y = 34, dx = 0, dy = -9, phase = 0.40, shape = "dot", peak = 0.90 },
    { x = 98, y = 48, dx = -2, dy = -8, phase = 0.85, shape = "soft", peak = 0.80 },
    { x = 160, y = 20, dx = 2, dy = -8, phase = 0.15, shape = "soft", peak = 0.80 },
  } },
  { name = "TrailFx", w = 256, h = 128, frames = 32, columns = 4, glitter = 96, under = "Trail", smoke = true, lights = {
    { x = 66, y = 62, dx = 0, dy = 0, phase = 0.00, shape = "halo", peak = 0.85, low = 0.25 },
    { x = 147, y = 47, dx = 0, dy = 0, phase = 0.35, shape = "halo", peak = 0.80, low = 0.10 },
    { x = 203, y = 26, dx = 0, dy = 0, phase = 0.70, shape = "halo", peak = 0.70, low = 0.10 },
    { x = 30, y = 30, dx = -3, dy = -8, phase = 0.25, shape = "star", peak = 1.00 },
    { x = 108, y = 34, dx = 3, dy = -10, phase = 0.75, shape = "star", peak = 1.00 },
    { x = 172, y = 26, dx = -2, dy = -9, phase = 0.10, shape = "star", peak = 0.90 },
    { x = 92, y = 82, dx = -3, dy = -9, phase = 0.55, shape = "soft", peak = 0.90 },
    { x = 168, y = 64, dx = 3, dy = -9, phase = 0.05, shape = "soft", peak = 0.80 },
    { x = 222, y = 46, dx = 3, dy = -8, phase = 0.40, shape = "soft", peak = 0.80 },
    { x = 20, y = 84, dx = -3, dy = -8, phase = 0.90, shape = "soft", peak = 0.80 },
    { x = 200, y = 108, dx = 3, dy = -8, phase = 0.65, shape = "dot", peak = 0.90 },
    { x = 120, y = 90, dx = -2, dy = -8, phase = 0.20, shape = "dot", peak = 0.90 },
    { x = 232, y = 20, dx = 2, dy = -6, phase = 0.50, shape = "dot", peak = 0.90 },
  } },
  { name = "Sparkle", w = 32, h = 32, frames = 16, columns = 16, lights = {
    { x = 16, y = 16, dx = 0, dy = 0, phase = 0, shape = "star", peak = 1 },
  } },
  { name = "Firefly", w = 16, h = 16, frames = 16, columns = 16, lights = {
    { x = 8, y = 8, dx = 0, dy = 0, phase = 0, shape = "fly", peak = 1, low = .35 },
  } },
}

-- 0 = empty, 1 to 9 = opacity in tenths, # = heart
local SHAPES = {
  dot  = { "030", "3#3", "030" },
  soft = { "0012100", "0135310", "1357531", "257#752", "1357531", "0135310", "0012100" },
  star = { "000010000", "000030000", "000161000", "001484100", "1368#8631", "001484100", "000161000", "000030000", "000010000" },
  fly  = { "00122100", "01355310", "135##531", "25####52", "25####52", "135##531", "01355310", "00122100" },
  halo = {},
}
for y = -10, 10 do -- round soft light, without a hard heart
  local row = ""
  for x = -10, 10 do row = row .. math.floor(math.max(0, 1 - math.sqrt(x * x + y * y) / 10.5) ^ 1.6 * 7 + .5) end
  SHAPES.halo[#SHAPES.halo + 1] = row
end

local function hex(s) -- Color() does not read "#rrggbb"
  local r, g, b = s:match("^#(%x%x)(%x%x)(%x%x)$")
  return Color { r = tonumber(r, 16), g = tonumber(g, 16), b = tonumber(b, 16), a = 255 }
end

-- glitter: single bright pixels scattered close to the silver, each with its own slow twinkle
local function chance(seed)
  local s = seed
  return function() s = (s * 1103515245 + 12345) % 2147483648; return math.floor(s / 65536) / 32768 end
end

local function glitter(art, count, seed)
  local rnd, out = chance(seed), {}
  while #out < count do
    local x, y = math.floor(rnd() * art.width), math.floor(rnd() * art.height)
    local near = false
    for r = 2, 9, 3 do
      for _, q in ipairs({ { r, 0 }, { -r, 0 }, { 0, r }, { 0, -r } }) do
        local u, v = x + q[1], y + q[2]
        if u >= 0 and v >= 0 and u < art.width and v < art.height and app.pixelColor.rgbaA(art:getPixel(u, v)) > 0 then near = true end
      end
    end
    if near then out[#out + 1] = { x = x, y = y, phase = rnd(), peak = .45 + .55 * rnd(), cross = rnd() > .82 } end
  end
  return out
end

local core, arm = hex(P.core), hex(P.arm)

local function stamp(rows)
  local im = Image(#rows[1], #rows, ColorMode.RGB)
  for y, row in ipairs(rows) do
    for x = 1, #row do
      local c = row:sub(x, x)
      if c == "#" then
        im:drawPixel(x - 1, y - 1, core)
      elseif c ~= "0" then
        im:drawPixel(x - 1, y - 1, Color { r = arm.red, g = arm.green, b = arm.blue, a = math.floor(tonumber(c) * 25.5 + .5) })
      end
    end
  end
  return im
end

-- smoke: threads of light that cross each other and flow along the silver, as in mana.lua
local haze = Color { r = (arm.red + 48) // 2, g = (arm.green + 118) // 2, b = (arm.blue + 240) // 2, a = 255 } -- half the blue of the mana spell
local SMOKE = {
  { 250, 110, 178, 68, 112, 116, 36, 86, 6 }, -- a cubic curve along each stem, then how far the threads part
  { 248, 104, 214, 66, 166, 94, 124, 48, 6 },
  { 250, 92, 238, 50, 194, 58, 186, 18, 6 },
  { 84, 44, 104, 6, 130, 34, 176, 10, 7 },    -- the breath of the moon
}
local function smoke(w, h, u)
  local v, im = {}, Image(w, h, ColorMode.RGB)
  local function splat(x, y, r, k)
    for j = math.floor(y - r), math.floor(y + r + 1) do
      for i = math.floor(x - r), math.floor(x + r + 1) do
        local q = ((i - x) ^ 2 + (j - y) ^ 2) / (r * r)
        if q < 1 and i >= 0 and j >= 0 and i < w and j < h then v[j * w + i] = (v[j * w + i] or 0) + k * (1 - q) ^ 2 end
      end
    end
  end
  local tau = 2 * math.pi
  for c, q in ipairs(SMOKE) do
    for k = 1, 4 do
      local lag = k * .7 + c * 1.9
      for i = 0, 260 do
        local t = i / 260
        local s = 1 - t
        local x = s ^ 3 * q[1] + 3 * s * s * t * q[3] + 3 * s * t * t * q[5] + t ^ 3 * q[7]
        local y = s ^ 3 * q[2] + 3 * s * s * t * q[4] + 3 * s * t * t * q[6] + t ^ 3 * q[8]
        y = y + q[9] * (.25 + t) * (math.sin(t * 9 + lag - u * tau) * .8 + math.sin(t * 15 - lag + u * tau) * .35)
        -- whole turns of u only: the last frame meets the first one
        local glow = math.max(0, math.sin(t * 11 + lag * 1.7 - u * tau) * .5 + .55) * math.sin(math.pi * t) ^ .8
        splat(x, y, 1.6, .30 * glow)
        if i % 6 == 0 then splat(x, y, 8, .055 * glow) end
      end
    end
  end
  for i, k in pairs(v) do
    k = 1 - math.exp(-k)
    local a = math.floor(k * 255)
    if a > 5 then
      local m = math.max(0, k - .35) * 1.1 -- the heart of a thread is paler
      im:drawPixel(i % w, i // w, Color { r = math.floor(haze.red + (core.red - haze.red) * m), g = math.floor(haze.green + (core.green - haze.green) * m), b = math.floor(haze.blue + (core.blue - haze.blue) * m), a = a })
    end
  end
  return im
end

local function round(v) return math.floor(v + .5) end

for _, fx in ipairs(FX) do
  local spr = Sprite(fx.w, fx.h, ColorMode.RGB)
  for _ = 2, fx.frames do spr:newEmptyFrame() end
  for _, f in ipairs(spr.frames) do f.duration = FRAME end

  local under, dust = spr.layers[1], nil
  if fx.under then -- the still ornament, only there to place the lights; never exported
    under.name = "repere (non exporte)"
    local art = Image { fromFile = app.fs.joinPath(P.root, "Media", fx.under .. "_" .. P.key .. ".png") }
    for _, f in ipairs(spr.frames) do spr:newCel(under, f, art, Point(0, 0)) end
    if fx.smoke then
      local veil = spr:newLayer()
      veil.name = "fumee magique"
      for n, f in ipairs(spr.frames) do spr:newCel(veil, f, smoke(fx.w, fx.h, (n - 1) / fx.frames), Point(0, 0)) end
    end
    dust = spr:newLayer()
    dust.name = "paillettes"
    local grains = glitter(art, fx.glitter, 1601 + fx.glitter)
    for n, f in ipairs(spr.frames) do
      local im = Image(fx.w, fx.h, ColorMode.RGB)
      for _, g in ipairs(grains) do
        local u = ((n - 1) / fx.frames + g.phase) % 1
        local a = math.sin(math.pi * u) ^ 2 * g.peak
        local function dot(x, y, c, k)
          if k > .03 then im:drawPixel(x, y, Color { r = c.red, g = c.green, b = c.blue, a = math.floor(k * 255) }) end
        end
        if g.cross then
          for _, q in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do dot(g.x + q[1], g.y + q[2], arm, a * .45) end
        end
        dot(g.x, g.y, core, a)
      end
      spr:newCel(dust, f, im, Point(0, 0))
    end
  end

  for i, l in ipairs(fx.lights) do
    local layer = spr:newLayer()
    layer.name = "lueur " .. i
    local im = stamp(SHAPES[l.shape])
    for n, f in ipairs(spr.frames) do
      local u = ((n - 1) / fx.frames + l.phase) % 1
      local wave = math.sin(math.pi * u) ^ 2 -- zero at both ends: the jump back to the start is invisible
      local low = l.low or 0
      local opacity = round(255 * (low + (l.peak - low) * wave))
      if opacity > 3 then
        local x = round(l.x + l.dx * u - im.width / 2)
        local y = round(l.y + l.dy * u - im.height / 2)
        spr:newCel(layer, f, im, Point(x, y)).opacity = opacity
      end
    end
  end
  if not fx.under then spr:deleteLayer(under) end
  local tag = spr:newTag(1, fx.frames)
  tag.name = "boucle"

  if fx.under then under.isVisible = false end
  local sheet = Image(fx.w * fx.columns, fx.h * math.ceil(fx.frames / fx.columns), ColorMode.RGB)
  for n = 1, fx.frames do
    local k = n - 1
    sheet:drawSprite(spr, n, Point(k % fx.columns * fx.w, k // fx.columns * fx.h))
  end
  sheet:saveAs(app.fs.joinPath(P.root, "Media", fx.name .. "_" .. P.key .. ".png"))
  if fx.under then
    under.isVisible = true
    under.isEditable = false
  end
  spr:saveAs(app.fs.joinPath(P.root, "Aseprite", fx.name .. "_" .. P.key .. ".aseprite"))
  spr:close()
end
print("fx " .. P.key .. " ok")
