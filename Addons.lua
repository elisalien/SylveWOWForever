-- Sylve: over the themes of the other addons.
--
-- Their files and their settings are not touched. Most of them draw with the game's borders and metals, or with
-- their own bronze: each time a picture is given to a texture, a hook looks at its name and, if it is a border or
-- a metal, gives it ours or the light of the moon. A slow walk through the frames, outside of combat, finds what
-- was drawn before us, and dresses the windows and buttons.
-- A color that means something (threat, dispel, rarity, selection) goes through as it is.

local _, ns = ...
local MEDIA = ns.MEDIA
local WHITE = "Interface\\Buttons\\WHITE8X8"
local MOON = { 0.66, 0.80, 1.00 }
local NIGHT = { 0.035, 0.055, 0.14 }
local weak = { __mode = "k" }

-- texture -> what we made of it: "metal", "dragon", "edge", "night" or "flat" (a background without a picture)
local kinds = setmetatable({}, weak)
local gone = setmetatable({}, weak) -- the pieces that our own frame replaces: they stay transparent
local rings, ringed = {}, setmetatable({}, weak)
local fresh = {} -- the frames that just got a border: the walk looks at them first

-- ---------------------------------------------------------------- which picture is what

local EDGES = {
  { "flareui[\\/]media[\\/]borders[\\/]flareui%-thin", "Edge-FlareUI-Thin.tga" },
  { "flareui[\\/]media[\\/]borders[\\/]flareui%-thick", "Edge-FlareUI-Thick.tga" },
  { "flareui[\\/]media[\\/]borders[\\/]flareui%-frames", "Edge-FlareUI-Frames.tga" },
  { "tooltips[\\/]ui%-tooltip%-border", "Edge-Tip.tga" },
  { "common[\\/]textpanel%-border", "Edge-Tip.tga" },
  { "friendsframe[\\/]ui%-toast%-border", "Edge-Tip.tga" },
  { "dialogframe[\\/]ui%-dialogbox%-border", "Edge-Dialog.tga" },
  { "dialogframe[\\/]ui%-dialogbox%-gold%-border", "Edge-Dialog.tga" },
  { "achievementframe[\\/]ui%-achievement%-woodborder", "Edge-Dialog.tga" },
}
local NIGHTS = { "dialogframe[\\/]ui%-dialogbox%-background", "dialogframe[\\/]ui%-dialogbox%-gold%-background" }
local METALS = {
  "flareui[\\/]media[\\/]frames[\\/]ring", "flareui[\\/]media[\\/]frames[\\/]plate",
  "healkit[\\/]media[\\/]portraitplate", "minimap[\\/]minimap%-trackingborder",
  "classtrainerframe[\\/]ui%-classtrainer%-filterborder",
}
-- Mastercraft has its own pictures: the frames and buttons take the light, not the icons, flags and landscapes
local CRAFT = { "border", "corner", "frame%-", "divider", "panel", "inset", "btn", "chip", "lang", "model", "bar%-frame",
  "bar%-cavity", "plaque", "bg%-", "nav%-hover", "nav%-pressed", "nav%-selected", "nav%-sep", "close", "sq%-", "tab%-", "input",
  "thumb", "check%-box", "icon%-frame", "header%-gem", "arrow" }
-- the golden dragon of the elites turns blue; the silver one of the rare creatures is not touched: they still differ
local DRAGON = { 0.45, 0.64, 1.00 }
local DRAGONS = { "%-portraiton%-boss%-gold", "flareui[\\/]media[\\/]frames[\\/]dragonboss", "flareui[\\/]media[\\/]frames[\\/]dragonelite" }
local FILES = { [136430] = "metal", [8036209] = "metal" } -- the ring of the minimap buttons, the trim of HealKit
local ATLASES = { "^ui%-frame%-metal", "^ui%-frame%-portraitmetal", "^ui%-frame%-diamondmetal", "^ui%-frame%-simplemetal",
  "^ui%-frame%-genericmetal", "^_ui%-frame%-", "^!ui%-frame%-", "^ui%-frame%-inner", "^heavybronze%-frame",
  "^ui%-hud%-minimap%-header%-button", "^ui%-hud%-minimap%-button$", "^ui%-hud%-unitframe%-smallcircle",
  "^ui%-hud%-unitframe%-.*portraiton$", "^ui%-hud%-unitframe%-.*portraitoff$", "%-portraiton%-vehicle$",
  "^questlog%-frame%-filigree", "^questlog%-frame%-devider", "^questlog_line", "^minimal%-scrollbar",
  "%-portraiton%-classresource$", "^ui%-castingbar%-frame", "^ui%-castingbar%-textbox",
  "^ui%-castingbar%-background", "^ui%-castingbar%-pip$",
  "%-cornerembellishment", "^talkingheads%-.*background", "^talkingheads%-portraitbg", "^tooltip%-.*nineslice",
  "^_tooltip%-", "^!tooltip%-", "^bag%-border", "^neutral%-nineslice", "^_neutral%-nineslice", "^!neutral%-nineslice" }

local known = {}
local function look(file)
  local answer = known[file]
  if answer ~= nil then return answer end
  answer = FILES[file] or false
  if type(file) == "string" then
    local low = file:lower()
    for _, e in ipairs(EDGES) do
      if low:find(e[1]) then answer = MEDIA .. e[2] end
    end
    for _, p in ipairs(NIGHTS) do
      if low:find(p) then answer = "night" end
    end
    for _, p in ipairs(METALS) do
      if low:find(p) then answer = "metal" end
    end
    for _, p in ipairs(DRAGONS) do
      if low:find(p) then answer = "dragon" end
    end
    local name = low:match("mastercraft[\\/]media[\\/]%a+[\\/]([%w%-]+)")
    for _, p in ipairs(name and CRAFT or {}) do
      if name:find("^" .. p) then answer = "metal" end
    end
  end
  known[file] = answer
  return answer
end

local atlases = {}
local function lookAtlas(atlas)
  local answer = atlases[atlas]
  if answer == nil then
    answer = false
    local low = atlas:lower()
    for _, p in ipairs(ATLASES) do
      if low:find(p) then answer = "metal" end
    end
    if low:find(DRAGONS[1]) then answer = "dragon" end
    atlases[atlas] = answer
  end
  return answer
end

-- ---------------------------------------------------------------- colors

-- grey, white or a trace of bronze: a color that only says "metal"
local function plain(r, g, b)
  if ns.secret(r) or ns.secret(g) or ns.secret(b) or type(r) ~= "number" then return end
  return r >= g - 0.02 and g >= b - 0.02 and r - b < 0.26 * math.max(r, 0.2)
end

-- the bronzes, wherever they are. Gold and orange are stronger: they show a selection or a rarity
local function silver(r, g, b)
  local hue = ns.warmth(r, g, b, 0.3)
  if not hue or hue < 0.48 or hue > 0.74 or r - b > r * 0.67 then return end
  local v = math.min(1, r * 1.15)
  return MOON[1] * v, MOON[2] * v, MOON[3] * v
end

local busy = false
local function color(t, r, g, b, a)
  if busy then return end
  local kind = kinds[t]
  local nr, ng, nb
  if kind == "night" then
    if plain(r, g, b) then nr, ng, nb = NIGHT[1], NIGHT[2], NIGHT[3] end
  elseif kind == "flat" then -- the darkest are the background, the others a line under the mouse: both stay apart
    if plain(r, g, b) and r < 0.3 then nr, ng, nb = 0.02 + r * 0.55, 0.03 + r * 0.75, 0.08 + r * 1.2 end
  elseif kind == "dragon" then
    if plain(r, g, b) then nr, ng, nb = DRAGON[1], DRAGON[2], DRAGON[3] end
  elseif kind and plain(r, g, b) then
    if r > 0.12 then nr, ng, nb = MOON[1] * r, MOON[2] * r, MOON[3] * r end -- black stays black
  else
    nr, ng, nb = silver(r, g, b)
  end
  if nr then
    busy = true
    if kind == "metal" or kind == "dragon" then t:SetDesaturated(true) end
    t:SetVertexColor(nr, ng, nb, a)
    busy = false
  end
  if gone[t] then t:SetAlpha(0) end
end

local function metal(t, kind)
  -- a copy that someone lights up in grey (threat, dispel) or adds as a glow is not the metal itself
  if kinds[t] == kind then return end
  if kinds[t] ~= "metal" and kinds[t] ~= "dragon" and (t:GetBlendMode() == "ADD" or t:IsDesaturated()) then return end
  kinds[t] = kind
  color(t, t:GetVertexColor())
end

local function forget(t)
  if kinds[t] == "metal" or kinds[t] == "dragon" then t:SetDesaturated(false) end
  kinds[t] = nil
end

local function picture(t, file, x, y)
  if busy or file == nil or ns.secret(file) then return end
  local kind = look(file)
  if not kind then
    if kinds[t] then forget(t) end
  elseif not t:IsForbidden() then
    if kind == "metal" or kind == "dragon" then
      metal(t, kind)
      if type(file) == "string" and file:lower():find("frames[\\/]ring") and kinds[t] and not ringed[t] then
        ringed[t] = true
        rings[#rings + 1] = t
      end
    else
      busy = true
      if kind == "night" then t:SetTexture(WHITE) else t:SetTexture(kind, x, y) end
      busy = false
      kinds[t] = kind == "night" and "night" or "edge"
      color(t, t:GetVertexColor())
    end
  end
end

local function atlas(t, name)
  if busy or ns.secret(name) or type(name) ~= "string" then return end
  local kind = lookAtlas(name)
  if not kind then
    if kinds[t] then forget(t) end
  elseif not t:IsForbidden() then
    metal(t, kind)
    if gone[t] then t:SetAlpha(0) end
    if name:lower():find("cornertopleft") then
      local slice = t:GetParent()
      fresh[#fresh + 1] = slice and slice:GetParent()
    end
  end
end

-- ---------------------------------------------------------------- ornaments

local decorated = {}
local function place(d)
  local f = d.frame
  local w, h = f:GetSize()
  if ns.secret(w) or ns.secret(h) or type(w) ~= "number" then return end
  local lit = (d.alpha or 1) > 0.3 -- without a border there is no light on it
  for _, p in ipairs(d.pieces) do
    local k = ns.sharp(p.art, f)
    -- the middle of these borders is 3 units inside the frame; line `p.line` of our picture lies on it
    -- a low frame is only a title: the moon stands on its border and never comes down on the text
    local out = p.line - 3 / k + (p.side == "TOP" and h < 60 and 5 or 0)
    p.art:ClearAllPoints()
    if p.side then
      local flat = p.side == "TOP" or p.side == "BOTTOM"
      local by = (p.side == "TOP" or p.side == "RIGHT") and out or -out
      p.art:SetPoint(p.side, f, p.side, flat and 0 or by, flat and by or 0)
    else
      p.art:SetPoint(p.point, f, p.point, p.x and out or -out, p.y and -out or out)
    end
    local shown = w >= p.w and h >= p.h
    p.art:SetShown(shown)
    for _, t in ipairs(p.fx) do t:SetShown(shown and lit) end
  end
end

-- the frame, or one that holds it, for which `test` says yes
local function inside(f, test)
  for _ = 1, 10 do
    if not f or f:IsForbidden() then return false end
    if test(f) then return true end
    f = f:GetParent()
  end
  return false
end
local function isMinimap(f) return f == _G.Minimap or f == _G.MinimapCluster end
local function isDecorated(f) return decorated[f] ~= nil end

local function decorate(f)
  local d = decorated[f]
  if d then place(d) return end
  local w, h = f:GetSize()
  if ns.secret(w) or ns.secret(h) or type(w) ~= "number" then return end
  local tracker = f:GetName() == "FlareUI_ObjectiveTracker"
  if not (w >= 170 and h >= 90) and not tracker then return end
  if inside(f:GetParent(), isDecorated) then return end -- one set of ornaments for a window, not one for each box
  d = { frame = f, pieces = {} }
  local function add(p, line, wide, high)
    p.line, p.w, p.h = line, wide, high
    d.pieces[#d.pieces + 1] = p
  end
  for _, p in ipairs(ns.corners(f, f, 6, "DecorCorner", 64, 12)) do add(p, 12.5, 170, 90) end
  -- the buttons of the minimap fill its top, and the coordinates are written under it
  local map = inside(f, isMinimap)
  for _, side in ipairs(map and { "LEFT", "RIGHT" } or { "BOTTOM", "LEFT", "RIGHT" }) do
    local p = ns.bud(f, f, 5, side, 21)
    p.side = side
    add(p, 21.5, side == "BOTTOM" and 220 or 170, side == "BOTTOM" and 90 or 200)
  end
  if not map then
    local p = ns.moon(f, f, 5, 0)
    p.side = "TOP"
    add(p, 34.5, 165, 0)
  end
  decorated[f] = d
  f:HookScript("OnSizeChanged", function() pcall(place, d) end)
  place(d)
end

-- The vine round a portrait. `about` says, each time we ask, whether it shows, whether the portrait is on the left of
-- its bars (the picture is drawn for the right), and the size of the picture if it does not follow a texture.
local halos = {}
local function halo(parent, layer, order, about, put)
  local art = parent:CreateTexture(nil, layer, nil, order)
  art.ignoreInLayout = true
  art:SetTexture(MEDIA .. "DecorHalo.png", "CLAMP", "CLAMP")
  put(art)
  halos[#halos + 1] = { art = art, about = about,
    fx = ns.climb(parent, layer, math.min(7, order + 1), "DecorHaloFx.png", art, function(t, l, r) t:SetTexCoord(l, r, 0, 1) end) }
end

local function tendHalo(h)
  local shown, left, size = h.about()
  shown, left = shown and true or false, left and true or false
  if size and not ns.secret(size) and size ~= h.size then
    h.size = size
    h.art:SetSize(size, size)
  end
  if shown ~= h.shown then
    h.shown = shown
    h.art:SetShown(shown)
    for _, t in ipairs(h.fx) do t:SetShown(shown) end
  end
  if left ~= h.left then
    h.left = left
    h.art:SetTexCoord(left and 1 or 0, left and 0 or 1, 0, 1)
    for i, t in ipairs(h.fx) do t:SetTexCoord((left and i or i - 1) / 3, (left and i - 1 or i) / 3, 0, 1) end
  end
end

-- FlareUI: its picture of the ring has the size and the center of ours, and it is turned when it stands on the left
local function flareRing(ring)
  local parent = ring:GetParent()
  if not parent or parent:IsForbidden() then return end
  local layer, order = ring:GetDrawLayer()
  halo(parent, layer, math.min(6, (order or 0) + 1), function() return ring:IsShown(), ring:GetTexCoord() == 1 end,
    function(art) art:SetAllPoints(ring) end)
end

-- the frames of the game itself: the ring is a part of the plate, 62.4 units wide, and it stands a little further out
-- than the face. RING is the size of our picture when its circle has the size of this ring
local RING, OUT = 124, 0.9
local function gameRings()
  for name, keys in pairs({ TargetFrame = { "TargetFrameContainer", "Portrait" }, FocusFrame = { "TargetFrameContainer", "Portrait" },
    PlayerFrame = { "PlayerFrameContainer", "PlayerPortrait" } }) do
    local box = _G[name] and _G[name][keys[1]]
    local face = box and box[keys[2]]
    if face and not box:IsForbidden() then
      local dragon = box.BossPortraitFrameTexture
      halo(box, "BACKGROUND", 3, function() return not (dragon and dragon:IsShown()), name == "PlayerFrame", RING end,
        function(art) art:SetPoint("CENTER", face, "CENTER", name == "PlayerFrame" and -OUT or OUT, 0) end)
    end
  end
end

-- HealKit: the vine round the portraits and a twig on the free corners of the bars. All of it stays on the trim or
-- outside; the bars, the icons and the alerts are drawn over it. The small frames of a raid stay bare.
local cells = {}
local function twigs(c)
  local b = c.frame
  local w, h = b:GetSize()
  if ns.secret(w) or ns.secret(h) or type(w) ~= "number" then return end
  local p = b.portrait
  local face = p and p.shown and p.ringL:IsShown() and (b.hkPortraitRight and "RIGHT" or "LEFT") or nil
  local trimmed = b.trim.TR:IsShown() or b.trim.TL:IsShown()
  if not c.list then
    if InCombatLockdown() or not b:IsVisible() then return end
    c.list = ns.corners(b.content, b.content, 5, "DecorTwig", 32, 8)
  end
  local k
  for _, t in ipairs(c.list) do k = ns.sharp(t.art, b.content) end
  local large = trimmed and w / k >= 100 and h / k >= 40
  for _, t in ipairs(c.list) do
    local out = 9.5 - 2 / k -- the trim runs 2 units inside the frame
    t.art:ClearAllPoints()
    t.art:SetPoint(t.point, b.content, t.point, t.x and out or -out, t.y and -out or out)
    ns.showPiece(t, large and not (face and t.point:find(face)) and true or false)
  end
  if face and not c.ringed and not InCombatLockdown() then
    c.ringed = true
    halo(b.content, "ARTWORK", 4, function()
      return p.shown and p.ringL:IsShown() and not p.dragon:IsShown(), not b.hkPortraitRight, b:GetHeight() * 2.03
    end, function(art) art:SetPoint("CENTER", p.ringL, "RIGHT") end)
  end
end

local function tend()
  if #rings > 0 and not InCombatLockdown() then
    for _, ring in ipairs(rings) do pcall(flareRing, ring) end
    rings = {}
  end
  for _, c in pairs(cells) do
    if c.frame:IsVisible() then pcall(twigs, c) end
  end
  for _, h in ipairs(halos) do pcall(tendHalo, h) end
  -- the ornaments fade with the border they hang on
  for f, d in pairs(decorated) do
    if f:IsVisible() and f.TopEdge then
      local _, _, _, a = f.TopEdge:GetVertexColor()
      if not ns.secret(a) and type(a) == "number" and a ~= d.alpha then
        d.alpha = a
        for _, p in ipairs(d.pieces) do p.art:SetAlpha(a) end
        place(d)
      end
    end
  end
end

-- ---------------------------------------------------------------- the walk

local PIECES = { "TopLeftCorner", "TopRightCorner", "BottomLeftCorner", "BottomRightCorner", "TopEdge", "BottomEdge",
  "LeftEdge", "RightEdge", "Center" }
local BASIC = { "TopLeftCorner", "TopRightCorner", "TopBorder", "BotLeftCorner", "BotRightCorner", "BottomBorder",
  "LeftBorder", "RightBorder", "Bg", "TitleBg", "TopTileStreaks" }
local SKIP = { Sylve = true, Ondine = true, MochiKawaii = true }

-- made by another addon? The game remembers who wrote each key
local function foreign(f, key)
  if type(issecurevariable) ~= "function" then return false end
  local secure, who = issecurevariable(f, key)
  local name = f:GetName()
  if secure and type(name) == "string" and _G[name] == f then secure, who = issecurevariable(_G, name) end
  return not secure and not SKIP[who or ""]
end

local function vanish(holder, keys)
  for _, key in ipairs(keys) do
    local t = holder[key]
    if type(t) == "table" and t.SetAlpha then
      gone[t] = true
      t:SetAlpha(0)
    end
  end
end

local function window(f)
  if not ns.windows then return end
  local slice = f.NineSlice
  if type(slice) == "table" then
    local corner = slice.TopLeftCorner
    local name = type(corner) == "table" and corner.GetAtlas and corner:GetAtlas()
    if ns.secret(name) or type(name) ~= "string" then return end
    name = name:lower()
    if name:find("diamondmetal") then
      vanish(slice, PIECES)
      ns.dressBox(f)
    elseif name:find("^ui%-frame%-") and not name:find("inner") and (f.TitleContainer or f.CloseButton or f.TitleText) then
      vanish(slice, PIECES)
      ns.dressWindow(f)
    end
  elseif f.TitleBg and f.TopBorder and f.BotLeftCorner then
    vanish(f, BASIC)
    ns.dressWindow(f)
  end
end

local function safely(how, f)
  local ok, problem = pcall(how, f)
  if not ok and not SKIP.told then
    SKIP.told = true -- once is enough
    geterrorhandler()(problem)
  end
end

local seen = setmetatable({}, weak)
local function backdrop(f)
  local info = f.backdropInfo
  if type(info) ~= "table" then return end
  local center = f.Center
  if type(center) == "table" and not kinds[center] then
    -- a flat dark background becomes the night; a dark color with a meaning (a red row) does not
    local r, g, b, a = center:GetVertexColor()
    if type(info.bgFile) == "string" and plain(r, g, b) and r < 0.2 then
      kinds[center] = "flat"
      color(center, r, g, b, a)
    end
  end
  if type(info.edgeFile) == "string" then
    local edge = look(info.edgeFile)
    if type(edge) == "string" and edge:find("Edge%-FlareUI") and not f:IsProtected() then decorate(f) end
  end
end

local function region(t)
  local kind = t:GetObjectType()
  if kind == "FontString" then
    if ns.colors then ns.recolor(t) end
  elseif kind == "Texture" and ns.skins and not kinds[t] then
    local name = t:GetAtlas()
    if type(name) == "string" and not ns.secret(name) and name ~= "" then
      atlas(t, name)
    else
      local file = t.GetTextureFilePath and t:GetTextureFilePath()
      if file == nil or (not ns.secret(file) and file == "") then file = t:GetTexture() end
      if not ns.secret(file) and file ~= nil then
        local what = look(file)
        if type(what) == "string" and what:find("^Interface") then
          picture(t, file, "REPEAT", "REPEAT")
        elseif what then
          picture(t, file)
        end
      end
    end
    if not kinds[t] then color(t, t:GetVertexColor()) end
  end
end

-- a cast bar of the game is a bar and carries its own frame: that one is metal
local function castParts(...)
  for i = 1, select("#", ...) do
    local t = select(i, ...)
    if not t:IsForbidden() and t:GetObjectType() == "Texture" and not kinds[t] then
      local name = t:GetAtlas()
      if type(name) == "string" and not ns.secret(name) and name:lower():find("^ui%-castingbar") then atlas(t, name) end
    end
  end
end

-- the empty part of a bar: a dark grey becomes the night
function ns.asNight(t)
  if kinds[t] then return end
  kinds[t] = "flat"
  color(t, t:GetVertexColor())
end

local function regions(...)
  for i = 1, select("#", ...) do
    local t = select(i, ...)
    if not t:IsForbidden() then pcall(region, t) end
  end
end

local function visit(f)
  if f:IsForbidden() then return end
  local kind = f:GetObjectType()
  -- the filling of a bar is its value: life, mana, a spell being cast
  if kind ~= "StatusBar" then regions(f:GetRegions()) end
  if not ns.skins then return end
  if kind == "StatusBar" then
    castParts(f:GetRegions())
    -- the cast bars of FlareUI, on every unit
    if type(f.Backdrop) == "table" and type(f.Border) == "table" and f.Time and f.Icon and f.bg then ns.castFill(f) end
  end
  backdrop(f)
  if type(f.trim) == "table" and f.trim.div and f.trim.TR and type(f.content) == "table" and not cells[f] then
    cells[f] = { frame = f }
  end
  if kind == "Button" and not f:IsProtected() and (f.Left and foreign(f, "Left")) then
    local red = ns.redButton(f)
    if red then ns.dressButton(f, red) end
  end
  local key = f.NineSlice and "NineSlice" or f.TitleBg and "TitleBg"
  if key and not f:IsProtected() and not ns.dressed[f] and foreign(f, key) then
    if not seen[f] then
      seen[f] = true
      f:HookScript("OnShow", function() safely(window, f) end)
    end
    if f:IsVisible() then safely(window, f) end
  end
end

-- First the frames that just got a border, then those added after the last one we know, then all the others again
-- and again: never more than a moment each time, never in combat
local last, spot
local first = true
local function walk()
  if InCombatLockdown() then return end
  local stop = debugprofilestop() + (first and 4 or 0.6)
  while #fresh > 0 do safely(visit, table.remove(fresh)) end
  while last do
    local ok, f = pcall(EnumerateFrames, last)
    if not ok or not f then break end
    last = f
    safely(visit, f)
    if debugprofilestop() > stop then return end
  end
  repeat
    local ok, f = pcall(EnumerateFrames, spot)
    if not ok or not f then
      last = last or spot
      spot, first = nil, false
      return
    end
    spot = f
    safely(visit, f)
  until debugprofilestop() > stop
end

-- ---------------------------------------------------------------- when

ns.atLoad(function()
  ns.skins = ns.on("addons") and not ns.mochi("windows")
  if not ns.skins then return end
  local methods = getmetatable(CreateFrame("Frame"):CreateTexture()).__index
  -- what we change ourselves passes here as well: `busy` lets it through
  local function on(method, how)
    hooksecurefunc(methods, method, function(...)
      if busy then return end
      pcall(how, ...)
      busy = false
    end)
  end
  on("SetVertexColor", color)
  on("SetTexture", picture)
  on("SetAtlas", atlas)
  hooksecurefunc(methods, "SetColorTexture", function(t, r, g, b, a)
    if busy then return end
    local nr, ng, nb = silver(r, g, b)
    if nr then
      busy = true
      pcall(t.SetColorTexture, t, nr, ng, nb, a)
      busy = false
    end
  end)
end)

ns.atLogin(function()
  if not ns.skins and not ns.colors then return end
  if ns.skins then pcall(gameRings) end
  ns.every(walk)
  local waited = 0
  ns.every(function()
    waited = waited + 1
    if waited % 3 == 0 and ns.skins then tend() end
  end)
end)
