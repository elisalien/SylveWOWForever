-- Sylve: the low mana spell, painted inside Aseprite. Blue in every palette: blue means mana.
--   aseprite -b --script-param root=<Sylve> --script mana.lua
--
-- Strips lie along the edges of the screen: the bottom row of the picture touches the border.
-- They repeat sideways, so the game can let them flow along the edge at different speeds.
--   ManaMist        256 x 128  deep blue haze
--   ManaWisps       512 x 128  volutes of magic smoke
--   ManaSparkA B C  256 x 128  sparks; the three take turns, so they twinkle
--   ManaSigil       256 x 256  moon circle, centered on each corner of the screen, turns slowly

local P = app.params
local rgba = app.pixelColor.rgba
local floor, min, max, sin, cos, sqrt, pi, abs = math.floor, math.min, math.max, math.sin, math.cos, math.sqrt, math.pi, math.abs
local BAYER = { { 0, 8, 2, 10 }, { 12, 4, 14, 6 }, { 3, 11, 1, 9 }, { 15, 7, 13, 5 } }
local STOPS = { { 10, 22, 96 }, { 22, 58, 186 }, { 48, 118, 240 }, { 112, 200, 255 }, { 232, 248, 255 } }

local function color(t, a)
  t = max(0, min(1, t)) * (#STOPS - 1)
  local i = min(#STOPS - 2, floor(t))
  local p, q, k = STOPS[i + 1], STOPS[i + 2], t - i
  return rgba(floor(p[1] + (q[1] - p[1]) * k), floor(p[2] + (q[2] - p[2]) * k), floor(p[3] + (q[3] - p[3]) * k), floor(max(0, min(1, a)) * 255))
end

local function chance(seed)
  local s = seed
  return function(a, b)
    s = (s * 1103515245 + 12345) % 2147483648
    return a + (b - a) * floor(s / 65536) / 32768
  end
end

local function hash(i, j, s) return (sin(i * 127.1 + j * 269.5 + s * 311.7) * 43758.5453) % 1 end
local function noise(x, y, nx, s) -- smooth; repeats every nx cells sideways
  local i, j, u, v = floor(x), floor(y), x % 1, y % 1
  u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
  local a, b = hash(i % nx, j, s), hash((i + 1) % nx, j, s)
  local c, d = hash(i % nx, j + 1, s), hash((i + 1) % nx, j + 1, s)
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
end

-- ------------------------------------------------------------------ light is added up first, then turned into pixels
local Light = {}
Light.__index = Light
local function light(w, h, wrap) return setmetatable({ w = w, h = h, wrap = wrap, v = {} }, Light) end

function Light:add(x, y, k)
  if self.wrap then x = x % self.w end
  if x >= 0 and y >= 0 and x < self.w and y < self.h then
    local i = y * self.w + x
    self.v[i] = (self.v[i] or 0) + k
  end
end

function Light:splat(x, y, r, k)
  for j = floor(y - r), floor(y + r + 1) do
    for i = floor(x - r), floor(x + r + 1) do
      local q = ((i - x) ^ 2 + (j - y) ^ 2) / (r * r)
      if q < 1 then self:add(i, j, k * (1 - q) ^ 2) end
    end
  end
end

function Light:paint(low, high, strength, steps)
  local im = Image(self.w, self.h, ColorMode.RGB)
  for i, v in pairs(self.v) do
    local x, y = i % self.w, i // self.w
    local k = 1 - math.exp(-v)
    local d = BAYER[y % 4 + 1][x % 4 + 1] / 16
    local a = floor(k * strength * steps + d) / steps
    if a > 0 then im:drawPixel(x, y, color(low + (high - low) * floor(k * 14 + d) / 14, a)) end
  end
  return im
end

local function document(name, w, h, layers)
  local spr = Sprite(w, h, ColorMode.RGB)
  for i, l in ipairs(layers) do
    local layer = i == 1 and spr.layers[1] or spr:newLayer()
    layer.name = l[1]
    spr:newCel(layer, spr.frames[1], l[2], Point(0, 0))
  end
  local out = Image(w, h, ColorMode.RGB)
  out:drawSprite(spr, 1)
  out:saveAs(app.fs.joinPath(P.root, "Media", name .. ".png"))
  spr:saveAs(app.fs.joinPath(P.root, "Aseprite", name .. ".aseprite"))
  spr:close()
end

-- ------------------------------------------------------------------ haze
do
  local L = light(256, 128, true)
  for y = 0, 127 do
    local d = (127 - y) / 127
    for x = 0, 255 do
      local n = .55 * noise(x / 32, y / 26, 8, 1) + .30 * noise(x / 16, y / 13, 16, 2) + .15 * noise(x / 8, y / 7, 32, 3)
      local reach = .42 + .62 * n
      if d < reach then L:add(x, y, 1.75 * (1 - d / reach) ^ 1.7) end
    end
  end
  document("ManaMist", 256, 128, { { "brume", L:paint(.04, .40, .84, 20) } })
end

-- ------------------------------------------------------------------ volutes
-- a wisp: a few threads of smoke that part, drift together and roll up
local function wisp(L, x0, y0, len, rise, curl, turn, threads, power)
  local pts = {}
  local n = 420
  for i = 0, n do -- the long drift
    local t = i / n
    pts[#pts + 1] = { x0 + len * t, y0 - rise * t * t * (3 - 2 * t) + 9 * sin(t * 2 * pi * 1.3 + x0) * (1 - t) ^ .7 }
  end
  local tx, ty = pts[#pts][1], pts[#pts][2]
  local cy = ty - turn * curl
  for i = 1, 560 do -- the roll
    local t = i / 560
    local a = turn * (pi / 2 - t * 2 * pi * 1.7)
    local r = curl * (1 - .86 * t ^ .8)
    pts[#pts + 1] = { tx + r * cos(a), cy + r * sin(a) }
  end
  local total = #pts
  for k = 1, threads do
    local side = (k - (threads + 1) / 2) / max(1, (threads - 1) / 2)
    for i = 2, total - 1 do
      local t = i / total
      local dx, dy = pts[i + 1][1] - pts[i - 1][1], pts[i + 1][2] - pts[i - 1][2]
      local m = sqrt(dx * dx + dy * dy) + 1e-6
      local part = side * (8.5 * sin(pi * min(1, t * 1.2)) ^ 1.2 + .8) * (.75 + .45 * sin(t * 11 + k * 1.7))
      local x, y = pts[i][1] - dy / m * part, pts[i][2] + dx / m * part
      local smoke = .35 + 1.1 * noise(t * 13 + k * 3.1, k * 1.7, 64, 5) -- the threads break up like smoke
      local fade = min(1, t * 2.4) ^ 1.6 * min(1, (1 - t) * 6) * smoke
      local step = m / 2
      L:splat(x, y, 1.7, power * step * .26 * fade * (1 - .45 * abs(side)))
      if k == (threads + 1) // 2 and i % 3 == 0 then L:splat(x, y, 11, power * step * .040 * fade) end -- the glow around the thread
    end
  end
  return pts[total][1], pts[total][2]
end

-- a ribbon that never ends: threads cross each other like a curtain of northern light
local function ribbon(L, y0, swing, turns, phase, threads, power)
  for k = 1, threads do
    local lag = k * .34
    for i = 0, 1023 do
      local x = i / 2
      local a = x / 512 * 2 * pi
      local y = y0 + swing * sin(a * turns + phase + lag) + swing * .45 * sin(a * (turns + 3) - phase + lag * 2.2)
      local glow = max(0, noise(x / 42.6667, k * .9, 12, 6) * 1.7 - .45)
      L:splat(x, y, 1.6, power * .17 * glow)
      if i % 6 == 0 then L:splat(x, y, 9, power * .030 * glow) end
    end
  end
end

local function star(im, x, y, size, power)
  local w, h = im.width, im.height
  local function dot(i, j, t, a)
    if j >= 0 and j < h and a > .03 then im:drawPixel(i % w, j, color(t, a * power)) end
  end
  if size >= 2 then
    local R = 2 + size * 2
    for j = -R, R do for i = -R, R do
      local q = sqrt(i * i + j * j) / R
      if q < 1 then dot(x + i, y + j, .62, floor((1 - q) ^ 2 * .8 * 14 + BAYER[(y + j) % 4 + 1][(x + i) % 4 + 1] / 16) / 14) end
    end end
  end
  for r = 1, size do
    for _, q in ipairs({ { r, 0 }, { -r, 0 }, { 0, r }, { 0, -r } }) do dot(x + q[1], y + q[2], .92, 1 - r / (size + 1)) end
  end
  dot(x, y, 1, 1)
end

do
  local far, near = light(512, 128, true), light(512, 128, true)
  local hearts = {}
  for _, w in ipairs({ { 20, 116, 120, 34, 10, 1 }, { 190, 112, 100, 22, 8, 1 }, { 330, 118, 130, 40, 12, 1 }, { 450, 110, 90, 18, 7, 1 } }) do
    wisp(far, w[1], w[2], w[3], w[4], w[5], w[6], 3, .55)
  end
  for _, w in ipairs({ { -30, 122, 150, 46, 17, 1 }, { 120, 120, 120, 26, 11, 1 }, { 228, 124, 150, 58, 20, 1 }, { 396, 120, 104, 32, 13, 1 } }) do
    hearts[#hearts + 1] = { wisp(near, w[1], w[2], w[3], w[4], w[5], w[6], 5, 1) }
  end
  ribbon(far, 74, 13, 2, .6, 6, .9)
  ribbon(near, 94, 11, 3, 2.1, 5, 1)
  local souls = Image(512, 128, ColorMode.RGB)
  for i, q in ipairs(hearts) do star(souls, floor(q[1] + .5), floor(q[2] + .5), i % 2 == 0 and 2 or 3, .9) end
  document("ManaWisps", 512, 128, { { "volutes lointaines", far:paint(.18, .62, .60, 16) }, { "volutes", near:paint(.24, .98, .92, 18) }, { "coeurs", souls } })
end

-- ------------------------------------------------------------------ sparks
for v, name in ipairs({ "A", "B", "C" }) do
  local rnd = chance(90 + v * 17)
  local im = Image(256, 128, ColorMode.RGB)
  for n = 1, 34 do
    local d = rnd(0, 1) ^ 1.6
    local size = n <= 2 and 4 or n <= 6 and 2 or n <= 15 and 1 or 0
    star(im, floor(rnd(0, 256)), 124 - floor(d * 112), size, (1 - d * .55) * rnd(.65, 1))
  end
  document("ManaSpark" .. name, 256, 128, { { "etincelles " .. name, im } })
end

-- ------------------------------------------------------------------ moon circle
do
  local L, im = light(256, 256), Image(256, 256, ColorMode.RGB)
  local C = 127.5
  local function ring(r, power, gap) -- gap: the line fades in and out around the circle
    for i = 0, floor(r * 14) do
      local a = i / (r * 14) * 2 * pi
      L:splat(C + r * cos(a), C + r * sin(a), 1.25, power * (gap and (.30 + .70 * max(0, sin(a * gap)) ^ .7) or 1))
    end
  end
  ring(118, .30)
  ring(112, .18, 6)
  ring(88, .26)
  ring(58, .22, 4)
  for i = 0, 71 do -- marks between the two outer rings
    local a = i / 72 * 2 * pi
    local long = i % 6 == 0
    for r = long and 104 or 109, 112, .4 do L:splat(C + r * cos(a), C + r * sin(a), 1.1, .40) end
  end
  for k = 0, 1 do -- a star with eight points: two squares
    for i = 0, 3 do
      local a, b = (i / 4 + k / 8) * 2 * pi, ((i + 1) / 4 + k / 8) * 2 * pi
      for t = 0, 1, .004 do
        L:splat(C + 88 * (cos(a) * (1 - t) + cos(b) * t), C + 88 * (sin(a) * (1 - t) + sin(b) * t), 1.2, .17)
      end
    end
  end
  for i = 0, 7 do -- the phases of the moon
    local a = i / 8 * 2 * pi + pi / 8
    local x, y, bite = C + 100 * cos(a), C + 100 * sin(a), abs(i - 4) / 4
    for j = -6, 6 do for u = -6, 6 do
      if u * u + j * j <= 30 then
        local cut = (u + (i < 4 and 1 or -1) * (12 - 12 * bite)) ^ 2 + j * j
        im:drawPixel(floor(x + u + .5), floor(y + j + .5), (bite < 1 and cut <= 34) and color(.30, .55) or color(.90 - .03 * (u + j), .92))
      end
    end end
    L:splat(x, y, 15, .80)
  end
  for i = 0, 7 do
    local a = i / 8 * 2 * pi
    star(im, floor(C + 88 * cos(a) + .5), floor(C + 88 * sin(a) + .5), i % 2 == 0 and 3 or 2, .95)
  end
  document("ManaSigil", 256, 256, { { "cercles", L:paint(.30, .92, .88, 16) }, { "lunes et etoiles", im } })
end
print("mana ok")
