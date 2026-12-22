-- Sylve: paints the enchanted forest behind the windows, layer by layer, inside Aseprite.
-- make_media.py runs it once per palette, with root=<Sylve> key=<palette> data=<json of the ramps>.
--
-- Pieces, so that a window of any size can be dressed:
--   Body     256 x 256  night haze, repeats both ways
--   Firs     512 x 80   far trees in the mist, repeats sideways, stands on the water strip
--   Rays     256 x 256  moonlight falling through lit leaves, top center
--   Tree     128 x 256  old trunk, bottom left corner; mirrored on the right
--   Canopy   512 x 112  leaves along the top, repeats sideways
--   Vine     48 x 112   hanging glowing blossoms
--   DustA B C 256 x 256 three veils of stars and glitter; the game fades them one after the other
-- Writes Aseprite/<name>_<key>.aseprite (all layers) and Media/<name>_<key>.png (flat).

local P = app.params
local file = io.open(P.data)
local RAMP = json.decode(file:read("a"))
file:close()

local TONES = 12
local rgba = app.pixelColor.rgba
local floor, min, max, sin, cos, sqrt, pi = math.floor, math.min, math.max, math.sin, math.cos, math.sqrt, math.pi

local function clamp(v, a, b) return max(a, min(b, v)) end
local function round(v) return floor(v + .5) end

-- ------------------------------------------------------------------ colors, dither, chance
local BAYER = { { 0, 8, 2, 10 }, { 12, 4, 14, 6 }, { 3, 11, 1, 9 }, { 15, 7, 13, 5 } }

local function ink(x, y, mat, tone, alpha, dither)
  local b = BAYER[y % 4 + 1][x % 4 + 1] / 16 - .47
  local k = clamp(round(tone * (TONES - 1) + b * (dither or .5)), 0, TONES - 1)
  local c = RAMP[mat][k + 1]
  return rgba(floor(c[1]), floor(c[2]), floor(c[3]), alpha or 255)
end

local function chance(seed)
  local s = seed * 7919 + 13
  return function(a, b)
    s = (s * 1103515245 + 12345) % 2147483648
    local r = floor(s / 65536) / 32768
    if a then return a + (b - a) * r end
    return r
  end
end

local function hash(i, j, s)
  local n = (i * 374761393 + j * 668265263 + s * 974634777) & 0x7fffffff
  n = ((n ~ (n >> 13)) * 1274126177) & 0x7fffffff
  return ((n ~ (n >> 16)) & 0xffff) / 65535
end

local function noise(x, y, nx, ny, s) -- smooth, repeats every nx, ny cells
  local i, j = floor(x), floor(y)
  local u, v = x - i, y - j
  u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
  local a, b = hash(i % nx, j % ny, s), hash((i + 1) % nx, j % ny, s)
  local c, d = hash(i % nx, (j + 1) % ny, s), hash((i + 1) % nx, (j + 1) % ny, s)
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
end

-- ------------------------------------------------------------------ a document made of named layers
local Piece = {}
Piece.__index = Piece

local function piece(name, w, h, wrapX, wrapY)
  local spr = Sprite(w, h, ColorMode.RGB)
  return setmetatable({ name = name, w = w, h = h, wx = wrapX, wy = wrapY, spr = spr, n = 0 }, Piece)
end

function Piece:layer(name)
  self.n = self.n + 1
  local l = self.n == 1 and self.spr.layers[1] or self.spr:newLayer()
  l.name = name
  local im = Image(self.w, self.h, ColorMode.RGB)
  self.todo = self.todo or {}
  self.todo[#self.todo + 1] = { l, im }
  local p = self
  return function(x, y, mat, tone, alpha, dither)
    x, y = round(x), round(y)
    if p.wx then x = x % p.w end
    if p.wy then y = y % p.h end
    if x >= 0 and y >= 0 and x < p.w and y < p.h then im:drawPixel(x, y, ink(x, y, mat, tone, alpha, dither)) end
  end, im, l
end

function Piece:done(flat)
  for _, t in ipairs(self.todo) do self.spr:newCel(t[1], self.spr.frames[1], t[2], Point(0, 0)) end
  if flat ~= false then
    local out = Image(self.w, self.h, ColorMode.RGB)
    out:drawSprite(self.spr, 1)
    out:saveAs(app.fs.joinPath(P.root, "Media", self.name .. "_" .. P.key .. ".png"))
  end
  self.spr:saveAs(app.fs.joinPath(P.root, "Aseprite", self.name .. "_" .. P.key .. ".aseprite"))
  self.spr:close()
end

-- ------------------------------------------------------------------ brushes
-- a soft round light: alpha in even steps, the denser part at the heart
local function glow(put, x, y, r, mat, tone, strength)
  for j = -floor(r), floor(r) do
    for i = -floor(r), floor(r) do
      local q = sqrt(i * i + j * j) / r
      if q < 1 then
        local a = (1 - q) ^ 2 * strength
        local step = floor(a * 14 + BAYER[(y + j) % 4 // 1 + 1][(x + i) % 4 // 1 + 1] / 16) / 14
        if step > 0 then put(x + i, y + j, mat, tone, floor(step * 255)) end
      end
    end
  end
end

-- leaves are little commas of 3 or 4 pixels; the first pixel catches the light
local LEAVES = {
  { { 0, 0 }, { 1, 0 }, { 1, 1 } }, { { 0, 0 }, { -1, 1 }, { 0, 1 } }, { { 0, 0 }, { 1, 0 }, { 2, 1 }, { 1, 1 } },
  { { 0, 0 }, { 0, 1 }, { 1, 1 } }, { { 0, 0 }, { -1, 0 }, { -2, 1 }, { -1, 1 } }, { { 0, 0 }, { 1, 0 } },
}

local function tuft(put, rnd, cx, cy, rx, ry, light, density)
  local leaves = {}
  for _ = 1, floor(rx * ry * (density or .42)) do
    local a, r = rnd(0, 2 * pi), sqrt(rnd())
    leaves[#leaves + 1] = { cx + rx * r * cos(a), cy + ry * r * sin(a), rnd(-.09, .09), floor(rnd(1, 6.99)) }
  end
  table.sort(leaves, function(a, b) return a[2] > b[2] end) -- the top leaves cover the lower ones
  for _, l in ipairs(leaves) do
    local nx, ny = (l[1] - cx) / rx, (l[2] - cy) / ry
    local tone = light * (.50 - .42 * ny - .16 * nx) + .05 + l[3]
    for i, q in ipairs(LEAVES[l[4]]) do
      put(l[1] + q[1], l[2] + q[2], "leaf", clamp(tone + (i == 1 and .12 * light or -.05 * i), .04, 1), 255, .2)
    end
  end
end

local function blossom(put, halo, x, y, size, mat) -- a hanging bell of light
  glow(halo, round(x), round(y + 1), 6 + size * 2, "fae", .28, .62)
  for j = 0, size + 1 do
    local half = j == 0 and 0 or min(size // 2 + (j < size and 1 or 0), size)
    for i = -half, half do
      put(x + i, y + j, mat or "fae", (i == 0 and j > 0 and j < size) and .95 or clamp(.62 - .10 * math.abs(i) - .05 * j, .2, 1), 255, 0)
    end
  end
end

local function flower(put, halo, x, y, mat)
  glow(halo, x, y, 6, "fae", .28, .45)
  for _, q in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do put(x + q[1], y + q[2], mat, .62 - .10 * q[2], 255, 0) end
  put(x, y, "fae", 1, 255, 0)
end

local function blade(put, x, y, h, bend, light)
  for i = 0, h do
    local t = i / h
    put(x + bend * t * t, y - i, "leaf", clamp((.10 + .62 * t) * light, .04, 1), 255, 0)
  end
end

-- ------------------------------------------------------------------ Body: night haze
do
  local p = piece("Body", 256, 256, true, true)
  local put = p:layer("nuit")
  for y = 0, 255 do
    for x = 0, 255 do
      local n = noise(x / 64, y / 64, 4, 4, 11) * .6 + noise(x / 32, y / 32, 8, 8, 12) * .28 + noise(x / 16, y / 16, 16, 16, 13) * .12
      put(x, y, "sky", clamp((n - .30) * .62, 0, .30), 255, 1.1)
    end
  end
  local star = p:layer("etoiles lointaines")
  local rnd = chance(14)
  for _ = 1, 70 do star(rnd(0, 256), rnd(0, 256), "sky", rnd(.5, .9), 255, 0) end
  p:done()
end

-- ------------------------------------------------------------------ Firs: far trees in the mist
do
  local p = piece("Firs", 512, 80, true)
  local rnd = chance(21)
  for row, k in ipairs({ { .52, 34, 62, 15, 110 }, { .30, 26, 50, 20, 170 }, { .10, 16, 38, 26, 235 } }) do
    local put = p:layer("sapins " .. row)
    local x = 0
    while x < 512 do
      local h = floor(rnd(k[2], k[3]) * (.62 + .5 * noise(x / 64, row, 8, 8, 22)))
      local lean = rnd(-1, 1)
      for j = 0, h do
        local t = j / h
        local tier = (j % 6) / 6
        local half = t * h * .24 * (.55 + .45 * tier) + rnd(0, .8)
        for i = -floor(half), floor(half) do
          local rim = (i == -floor(half) and j % 3 == 0) and .14 or 0
          put(x + i + lean * (1 - t), 80 - h + j, "sky", k[1] + rim, k[5], .3)
        end
      end
      x = x + floor(rnd(k[4] * .5, k[4] * 1.3))
    end
    local mist = p:layer("brume " .. row)
    for y = 40, 79 do
      for mx = 0, 511 do
        local m = noise(mx / 32, y / 9, 16, 9, 23 + row) * (y - 40) / 40
        if m > .30 then mist(mx, y, "sky", .72, floor(clamp((m - .30) * 1.5, 0, .4) * 12) / 12 * 255 // 1, 0) end
      end
    end
  end
  p:done()
end

-- ------------------------------------------------------------------ Rays: moonlight through lit leaves
do
  local p = piece("Rays", 256, 256)
  local put = p:layer("rayons")
  local SHAFTS = { { -46, 15, .50 }, { -20, 12, .85 }, { 4, 17, 1.0 }, { 32, 10, .75 }, { 54, 13, .45 } }
  for y = 0, 255 do
    local fall = (1 - y / 256) ^ 1.25 * min(1, .35 + y / 40)
    for x = 0, 255 do
      local a = 0
      for _, s in ipairs(SHAFTS) do
        local mid = 128 + s[1] * (.62 + y / 250)
        local half = s[2] * (.55 + y / 210)
        local d = math.abs(x - mid) / half
        if d < 1 then a = a + s[3] * min(1, (1 - d) * 1.7) * .34 end
      end
      local veil = max(0, 1 - ((x - 128) / 108) ^ 2 - ((y - 40) / 190) ^ 2) * .18
      a = (a + veil) * fall
      local step = floor(a * 18 + BAYER[y % 4 + 1][x % 4 + 1] / 16) / 18
      if step > 0 then put(x, y, "fae", .24 + .12 * fall, floor(step * 255), 0) end
    end
  end
  local rnd = chance(31)
  local leaves = p:layer("feuilles eclairees")
  local spots = {}
  for _ = 1, 30 do
    local a = rnd(-1, 1)
    spots[#spots + 1] = { 128 + a * 74, rnd(2, 40) * (1 - a * a * .75), rnd(8, 15), 1.12 - math.abs(a) * .55 }
  end
  table.sort(spots, function(a, b) return a[4] < b[4] end)
  for _, s in ipairs(spots) do tuft(leaves, rnd, s[1], s[2], s[3], s[3] * .52, s[4], .36) end
  local tips = p:layer("eclats")
  for _ = 1, 34 do
    local a = rnd(-1, 1) * rnd(.3, 1)
    tips(128 + a * 60, rnd(4, 40) * (1 - a * a * .6), "fae", rnd(.75, 1), 255, 0)
  end
  p:done()
end

-- ------------------------------------------------------------------ Tree: an old trunk on the left
local function limb(put, path, r0, r1, seed, light) -- a bark tube along a list of points
  for n = 1, #path - 1 do
    local a, b = path[n], path[n + 1]
    local len = sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
    for s = 0, len, .4 do
      local t = (n - 1 + s / len) / (#path - 1)
      local x, y = a[1] + (b[1] - a[1]) * s / len, a[2] + (b[2] - a[2]) * s / len
      local r = r0 + (r1 - r0) * t
      local dx, dy = -(b[2] - a[2]) / len, (b[1] - a[1]) / len
      for i = -r, r, .5 do
        local v = i / r
        local grain = noise(v * 3.2 + 20, (n * 9 + s) / 11, 64, 64, seed)
        local tone = .15 + .22 * (grain - .35) + light * max(0, -v) ^ 2 * .42
        if math.abs(v) > .92 then tone = v < 0 and tone + light * .18 or .02 end
        put(x + dx * i, y + dy * i, "wood", clamp(tone, .03, .75), 255, .4)
      end
    end
  end
end

local function curve(a, b, c, n)
  local out = {}
  for i = 0, n do
    local t = i / n
    out[#out + 1] = { (1 - t) ^ 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1], (1 - t) ^ 2 * a[2] + 2 * t * (1 - t) * b[2] + t * t * c[2] }
  end
  return out
end

do
  local p = piece("Tree", 128, 256)
  local rnd = chance(41)
  local back = p:layer("branches")
  limb(back, curve({ 20, 92 }, { 34, 44 }, { 112, 26 }, 12), 6, 1, 42, .5)
  limb(back, curve({ 16, 70 }, { 40, 22 }, { 66, 0 }, 10), 6, 1.4, 43, .5)
  limb(back, curve({ 24, 128 }, { 40, 104 }, { 74, 98 }, 8), 3.4, .7, 44, .5)
  local trunk = p:layer("tronc")
  for y = 0, 255 do
    local t = y / 255
    local foot = max(0, t - .70) / .30
    local mid = 6 + 8 * sin(t * 4.4 + .6) + 4 * sin(t * 9)
    local half = 13 + 4 * (1 - t) + 24 * foot ^ 1.5 + 1.6 * noise(y / 7, 3, 64, 8, 45)
    for x = 0, floor(mid + half) do
      local v = (x - mid) / half
      local ridge = math.abs(noise(v * 5 + 9 + .9 * noise(y / 34, 2, 16, 8, 46), y / 26, 32, 16, 47) - .5)
      local tone = .15 + .18 * noise(v * 9 + 12, y / 9, 64, 64, 48)
      if ridge < .05 then tone = .03 elseif ridge < .12 then tone = tone + .15 end
      tone = tone + max(0, v - .35) ^ 1.5 * .80 -- the moonlit side faces the clearing
      if v > .95 then tone = tone - .10 end
      trunk(x, y, "wood", clamp(tone, .02, .62), 255, .4)
    end
  end
  local moss = p:layer("mousse et lierre")
  for _ = 1, 26 do
    local y = rnd(20, 250)
    local t = y / 255
    local mid = 6 + 8 * sin(t * 4.4 + .6) + 4 * sin(t * 9)
    local half = 13 + 4 * (1 - t) + 24 * max(0, (t - .70) / .30) ^ 1.5
    tuft(moss, rnd, mid + half * rnd(.35, .95), y, rnd(3, 7), rnd(2, 4), rnd(.40, .78), .5)
  end
  for _, b in ipairs({ { 72, 97, 9, .55 }, { 60, 100, 6, .42 }, { 108, 27, 10, .55 }, { 92, 30, 9, .45 } }) do
    tuft(moss, rnd, b[1], b[2], b[3], b[3] * .5, b[4], .5)
  end
  local bush = p:layer("sous-bois")
  local halo = p:layer("lueurs")
  local bloom = p:layer("fleurs")
  for _ = 1, 15 do
    local x = rnd(-4, 76)
    tuft(bush, rnd, x, 252 - max(0, 26 - x * .36) * rnd(.2, 1), rnd(7, 13), rnd(4, 7), rnd(.40, .72), .45)
  end
  for _ = 1, 46 do
    local x = rnd(0, 96)
    blade(bush, x, 256, floor(rnd(6, 20) * (1 - x / 190)), rnd(-4, 5), rnd(.6, 1))
  end
  for _, f in ipairs({ { 12, 226 }, { 27, 236 }, { 41, 229 }, { 55, 243 }, { 70, 238 }, { 84, 247 }, { 6, 243 }, { 38, 247 } }) do
    flower(bloom, halo, f[1], f[2], f[1] % 2 == 0 and "cap" or "gem")
  end
  for _, b in ipairs({ { 101, 33, 2 }, { 110, 32, 3 }, { 88, 36, 2 } }) do
    for j = -4, 0 do bloom(b[1], b[2] + j, "leaf", .3, 255, 0) end
    blossom(bloom, halo, b[1], b[2], b[3])
  end
  p:done()
end

-- ------------------------------------------------------------------ Canopy: leaves along the top
do
  local p = piece("Canopy", 512, 112, true)
  local rnd = chance(51)
  local function edge(x) return 18 + 26 * noise(x / 64, 1, 8, 4, 52) + 12 * noise(x / 25.6, 2, 20, 4, 53) end
  local dark = p:layer("masse sombre")
  for x = 0, 511 do
    local e = edge(x) * .72
    for y = 0, floor(e) do dark(x, y, "leaf", .06 + .05 * noise(x / 8, y / 8, 64, 16, 54), 255, .4) end
  end
  for row, k in ipairs({ { 62, .30, .95 }, { 54, .50, .70 }, { 38, .82, .42 } }) do
    local put = p:layer("feuillage " .. row)
    for i = 1, k[1] do
      local x = (i + rnd(-.5, .5)) * 512 / k[1]
      local open = noise(x / 51.2, 7, 10, 8, 55) -- where the moon comes through
      tuft(put, rnd, x, edge(x) * k[3] * rnd(.55, 1), rnd(9, 17), rnd(5, 9), k[2] * (.45 + .85 * open), .40)
    end
  end
  local strands = p:layer("lianes")
  local halo = p:layer("lueurs")
  local bloom = p:layer("fleurs de lumiere")
  for i = 1, 30 do
    local x = (i + rnd(-.4, .4)) * 512 / 30
    local top, len = edge(x) * .7, rnd(10, 40)
    for j = 0, len do
      strands(x + 1.2 * sin(j / 6 + i), top + j, "leaf", .20 + .22 * j / len, 255, 0)
      if j % 5 == 2 then strands(x + 1.2 * sin(j / 6 + i) + (j % 10 == 2 and 1 or -1), top + j, "leaf", .46, 255, 0) end
    end
    if i % 3 == 0 then blossom(bloom, halo, round(x + 1.2 * sin(len / 6 + i)), floor(top + len), floor(rnd(2, 3.99))) end
  end
  for _ = 1, 40 do
    local x = rnd(0, 512)
    bloom(x, edge(x) * rnd(.2, .95), "fae", rnd(.6, 1), 255, 0)
  end
  p:done()
end

-- ------------------------------------------------------------------ Vine: a cascade of light
do
  local p = piece("Vine", 48, 112)
  local rnd = chance(61)
  local stem = p:layer("tiges")
  local halo = p:layer("lueurs")
  local bloom = p:layer("grappes")
  for i, s in ipairs({ { 9, 48 }, { 17, 84 }, { 25, 62 }, { 32, 98 }, { 40, 40 } }) do
    for j = 0, s[2] do
      local x = s[1] + 1.6 * sin(j / 11 + i)
      stem(x, j, "leaf", .22 + .2 * j / s[2], 255, 0)
      if j % 6 == 3 then
        local d = (j // 6) % 2 == 0 and 1 or -1
        stem(x + d, j, "leaf", .62, 255, 0)
        stem(x + 2 * d, j + 1, "leaf", .44, 255, 0)
      end
      if j > s[2] * .45 and j % 9 == 4 then blossom(bloom, halo, round(x + rnd(-2, 2)), j, floor(rnd(2, 3.5))) end
    end
    blossom(bloom, halo, round(s[1] + 1.6 * sin(s[2] / 11 + i)), s[2], 4)
  end
  p:done()
end

-- ------------------------------------------------------------------ Dust: three veils of stars
do
  local p = piece("Dust", 256, 256, true, true)
  local images = {}
  for v = 1, 3 do
    local put, im, layer = p:layer("voile " .. ("ABC"):sub(v, v))
    local rnd = chance(70 + v)
    images[v] = { im, layer }
    for _ = 1, 3 do glow(put, floor(rnd(0, 256)), floor(rnd(0, 256)), rnd(9, 14), "fae", .26, .40) end
    for _ = 1, 38 do put(rnd(0, 256), rnd(0, 256), "fae", rnd(.45, 1), floor(rnd(110, 230)), 0) end -- glitter
    for _ = 1, 13 do -- small crosses
      local x, y = floor(rnd(0, 256)), floor(rnd(0, 256))
      glow(put, x, y, 5, "fae", .28, .55)
      for _, q in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do put(x + q[1], y + q[2], "fae", .6, 170, 0) end
      put(x, y, "fae", 1, 255, 0)
    end
    for _ = 1, 4 do -- glowing stars
      local x, y = floor(rnd(0, 256)), floor(rnd(0, 256))
      glow(put, x, y, 11, "fae", .28, .80)
      for r = 1, 4 do
        for _, q in ipairs({ { -r, 0 }, { r, 0 }, { 0, -r }, { 0, r } }) do put(x + q[1], y + q[2], "fae", 1 - r * .14, 255 - r * 48, 0) end
      end
      for _, q in ipairs({ { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } }) do put(x + q[1], y + q[2], "fae", .7, 120, 0) end
      put(x, y, "fae", 1, 255, 0)
    end
  end
  for v, name in ipairs({ "DustA", "DustB", "DustC" }) do
    images[v][1]:saveAs(app.fs.joinPath(P.root, "Media", name .. "_" .. P.key .. ".png"))
  end
  p:done(false)
end
print("scene " .. P.key .. " ok")
