-- Sylve: the low mana glow of HealKit ("Blue screen edges"), redrawn as moonlit magic.
--
-- HealKit keeps all the logic: the level you chose, the hidden mana value, death, the slider's preview.
-- Its glow is a frame whose alpha jumps from 0 to 1 below the level, and back above it. We make its four
-- plain gradients transparent and show our own pictures, which follow that alpha softly: see "the fade".
-- That alpha can be a secret value: we hand it over to the game, we never test it nor count with it.
-- If a new version of HealKit builds its glow another way, we find nothing and its own glow stays.

local _, ns = ...
local MEDIA = "Interface\\AddOns\\Sylve\\Media\\"
local DEEP = 128   -- depth of the strips
local FADE = 120   -- the volutes fade out near the corners
local STEP = 1 / 30
local STAGES = 8   -- of the fade: more stages, a longer and softer fade
local LINGER = 5   -- seconds left to the fade once the glow is turned off in HealKit

-- picture, width, speed along the edge (units per second), fades near the corners, layer order
local STRIPS = {
  { file = "ManaMist.png", width = 256, speed = 5, order = 1, breath = true },
  { file = "ManaWisps.png", width = 512, speed = -14, order = 3, breath = true, fade = true },
  { file = "ManaSparkA.png", width = 256, speed = 4, order = 4, phase = 0 },
  { file = "ManaSparkB.png", width = 256, speed = 7, order = 5, phase = 1 / 3 },
  { file = "ManaSparkC.png", width = 256, speed = 10, order = 6, phase = 2 / 3 },
}
local EDGES = { "BOTTOM", "TOP", "LEFT", "RIGHT" }
local CORNERS = { "BOTTOMLEFT", "BOTTOMRIGHT", "TOPLEFT", "TOPRIGHT" }

local root, source -- our pictures; HealKit's glow, whose alpha we follow
local pieces, sigils = {}, {}

-- a slow wave between 0 and 1
local function wave(t, period, phase)
  return 0.5 + 0.5 * math.sin((t / period + (phase or 0)) * 2 * math.pi)
end

-- HealKit's glow has no name: an unnamed background frame holding one frame, holding one frame
-- with four textures and nothing else
local function onlyChild(f)
  if f:GetNumRegions() == 0 and f:GetNumChildren() == 1 then return (f:GetChildren()) end
end

local function isGlow(f)
  if f:IsForbidden() or f:GetName() or f:GetFrameStrata() ~= "BACKGROUND" or f:IsMouseEnabled() then return end
  local fader = onlyChild(f)
  local pulse = fader and onlyChild(fader)
  if not pulse or pulse:GetNumChildren() ~= 0 or pulse:GetNumRegions() ~= 4 then return end
  local gradients = { pulse:GetRegions() }
  for _, r in ipairs(gradients) do
    if r:GetObjectType() ~= "Texture" then return end
  end
  return fader, gradients
end

local function findGlow()
  for _, f in ipairs({ UIParent:GetChildren() }) do
    local ok, fader, gradients = pcall(isGlow, f)
    if ok and fader then return f, gradients end
  end
end

-- one stretch of an edge, from a to b; positions go from left to right, or from top to bottom
local function addPiece(strip, edge, part)
  local t = root:CreateTexture(nil, "BACKGROUND", nil, strip.order)
  t:SetTexture(MEDIA .. strip.file, "REPEAT", "REPEAT")
  pieces[#pieces + 1] = { tex = t, strip = strip, edge = edge, part = part }
end

local function layout()
  local w, h = root:GetWidth(), root:GetHeight()
  local clear, full = CreateColor(1, 1, 1, 0), CreateColor(1, 1, 1, 1)
  for _, p in ipairs(pieces) do
    local flat = p.edge == "BOTTOM" or p.edge == "TOP"
    local len = flat and w or h
    p.len, p.a, p.b = len, 0, len
    if p.part == "first" then p.b = FADE
    elseif p.part == "middle" then p.a, p.b = FADE, len - FADE
    elseif p.part == "last" then p.a = len - FADE end
    local t = p.tex
    t:ClearAllPoints()
    if flat then
      local side = p.edge .. "LEFT"
      t:SetPoint(side, root, side, p.a, 0)
      t:SetSize(p.b - p.a, DEEP)
    else
      local side = "TOP" .. p.edge
      t:SetPoint(side, root, side, 0, -p.a)
      t:SetSize(DEEP, p.b - p.a)
    end
    -- (a vertical gradient is given from the bottom to the top)
    if p.part == "first" then
      if flat then t:SetGradient("HORIZONTAL", clear, full) else t:SetGradient("VERTICAL", full, clear) end
    elseif p.part == "last" then
      if flat then t:SetGradient("HORIZONTAL", full, clear) else t:SetGradient("VERTICAL", clear, full) end
    end
  end
end

-- the bottom row of a picture always touches the border of the screen
local function flow(p, now)
  local width, len = p.strip.width, p.len
  local off = (now * p.strip.speed) % width
  local t = p.tex
  if p.edge == "BOTTOM" then
    local u, v = (p.a + off) / width, (p.b + off) / width
    t:SetTexCoord(u, 0, u, 1, v, 0, v, 1)
  elseif p.edge == "TOP" then
    local u, v = (len - p.a + off) / width, (len - p.b + off) / width
    t:SetTexCoord(u, 1, u, 0, v, 1, v, 0)
  elseif p.edge == "LEFT" then
    local u, v = (p.a + off) / width, (p.b + off) / width
    t:SetTexCoord(u, 1, v, 1, u, 0, v, 0)
  else
    local u, v = (len - p.a + off) / width, (len - p.b + off) / width
    t:SetTexCoord(u, 0, v, 0, u, 1, v, 1)
  end
end

local function glowIsOff()
  local db = _G.HealKit and _G.HealKit.db
  return not db or (db.manaGlowAt or 0) <= 0
end

-- The fade. An addon cannot compute with a secret value, but the bars of the game can glide to one, and
-- give the value they are passing through. So each bar follows the bar before it, and the first follows
-- HealKit. One bar alone starts with a jerk; eight in a row leave 0 gently and settle gently on 1.
-- The bars are one pixel wide and transparent; they must be shown, or the game would not move them.
local stages = {}
local GLIDE = Enum and Enum.StatusBarInterpolation and Enum.StatusBarInterpolation.ExponentialEaseOut

local function buildFade()
  for i = 1, STAGES do
    local bar = CreateFrame("StatusBar", nil, root)
    bar:SetSize(1, 1)
    bar:SetPoint("BOTTOMLEFT", root, "BOTTOMLEFT")
    bar:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
    bar:SetIgnoreParentAlpha(true)
    bar:SetAlpha(0)
    bar:SetMinMaxValues(0, 1)
    bar:SetValue(0)
    bar:GetInterpolatedValue() -- (an error here, on a client without it, leaves HealKit's own glow)
    stages[i] = bar
  end
end

local function fade()
  local value = source:GetAlpha()
  for _, bar in ipairs(stages) do
    bar:SetValue(value, GLIDE)
    value = bar:GetInterpolatedValue()
  end
  root:SetAlpha(value)
end

local elapsed, idle = 0, 0
local function onUpdate(_, dt)
  -- turned off in HealKit: the fade still goes to its end, then nothing runs any more
  idle = glowIsOff() and idle + dt or 0
  if idle > LINGER then return end
  fade()
  elapsed = elapsed + dt
  if elapsed < STEP then return end
  elapsed = 0
  local now = GetTime()
  local breath = 0.72 + 0.28 * wave(now, 3.2)
  for _, p in ipairs(pieces) do
    flow(p, now)
    p.tex:SetAlpha(p.strip.breath and breath or wave(now, 2.4, p.strip.phase))
  end
  local angle = -(now * math.rad(4)) % (2 * math.pi)
  for _, s in ipairs(sigils) do
    s:SetRotation(angle)
    s:SetAlpha(breath * 0.9)
  end
end

local function build()
  if root then return true end
  if not GLIDE then return false end
  local glow, gradients = findGlow()
  if not glow then return false end
  source = glow
  -- beside HealKit's glow, not inside: inside, its jumps would show
  root = CreateFrame("Frame", nil, UIParent)
  root:SetAllPoints(UIParent)
  root:SetFrameStrata("BACKGROUND")
  root:EnableMouse(false)
  root:SetAlpha(0)
  buildFade()
  for _, strip in ipairs(STRIPS) do
    for _, edge in ipairs(EDGES) do
      if strip.fade then
        addPiece(strip, edge, "first")
        addPiece(strip, edge, "middle")
        addPiece(strip, edge, "last")
      else
        addPiece(strip, edge, "whole")
      end
    end
  end
  for _, corner in ipairs(CORNERS) do
    local t = root:CreateTexture(nil, "BACKGROUND", nil, 2)
    t:SetTexture(MEDIA .. "ManaSigil.png")
    t:SetSize(256, 256)
    t:SetPoint("CENTER", root, corner)
    sigils[#sigils + 1] = t
  end
  layout()
  root:SetScript("OnSizeChanged", layout)
  root:SetScript("OnUpdate", onUpdate)
  for _, g in ipairs(gradients) do g:SetAlpha(0) end -- last: HealKit's glow stays if anything above fails
  return true
end

-- HealKit builds its glow at login; a few tries, in case it comes after us
local watch = CreateFrame("Frame")
watch:RegisterEvent("PLAYER_LOGIN")
watch:SetScript("OnEvent", function()
  if not _G.HealKit then return end
  local tries = 0
  local function try()
    tries = tries + 1
    if not build() and tries < 5 then C_Timer.After(1, try) end
  end
  C_Timer.After(0, try)
end)

-- /sylve mana: the glow comes, stays a few seconds and goes, whatever your mana
ns.command(function(word)
  if word ~= "mana" then return false end
  local kit = _G.HealKit
  if not root or not kit or not kit.LowManaDemo then
    ns.say("halo de mana introuvable : il faut HealKit.", "no mana glow: it needs HealKit.")
  elseif glowIsOff() then
    ns.say("dans HealKit, règle d'abord les bords bleus de l'écran (Blue screen edges).",
      "first set Blue screen edges in HealKit.")
  else
    kit:LowManaDemo(true, 5)
  end
  return true
end)
