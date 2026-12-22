-- Sylve: the cast bar: spells, hearthstone, crafting, fishing.
--
-- The game's own bar and the bars of FlareUI get our filling. Yours also gets the moon, a curl on each end, smoke that
-- drifts in the filled part and a light on its front. The filling is tinted, never replaced by a fixed color: FlareUI
-- keeps the colors chosen in its settings, an interrupted spell stays red, one that cannot be interrupted stays grey.

local _, ns = ...
local FILL = ns.MEDIA .. "CastFill.png"
local MOON = { 0.66, 0.80, 1.00 }

-- ---------------------------------------------------------------- the filling

local filled = setmetatable({}, { __mode = "k" })
function ns.castFill(bar)
  if filled[bar] then return end
  filled[bar] = true
  local busy = false
  local function put()
    if busy then return end
    busy = true
    bar:SetStatusBarTexture(FILL)
    busy = false
  end
  hooksecurefunc(bar, "SetStatusBarTexture", put)
  put()
  ns.asNight(bar.bg)
end

-- the game's bar has a colored picture for each kind of spell. No tint here: its picture means something and stays
local TINTS = {
  standard = { 0.46, 0.66, 1.00 }, applyingtalents = { 0.46, 0.66, 1.00 }, applyingcrafting = { 0.74, 0.82, 1.00 },
  channel = { 0.42, 0.88, 0.98 },
}
local function gameFill(bar)
  local kind = bar.barType or "standard"
  local tint = not ns.secret(kind) and TINTS[kind]
  if not tint then return end
  bar:SetStatusBarTexture(FILL)
  bar:SetStatusBarColor(tint[1], tint[2], tint[3])
end

-- ---------------------------------------------------------------- the ornaments

local dressed = {}

-- `inner`: how far the middle of the border is inside `holder`, in units
local function place(d)
  local w, h = d.bar:GetSize()
  if ns.secret(w) or ns.secret(h) or type(w) ~= "number" then return end
  local k = ns.sharp(d.moon.art, d.holder)
  d.moon.art:ClearAllPoints()
  d.moon.art:SetPoint("TOP", d.holder, "TOP", 0, 34.5 - d.inner / k + 5)
  for side, p in pairs(d.tips) do
    ns.sharp(p.art, d.holder)
    local out = 22 - d.inner / k
    p.art:ClearAllPoints()
    p.art:SetPoint(side, d.holder, side, side == "LEFT" and -out or out, 0)
  end
  d.span = w / (512 * k)
  d.front:SetSize(h * 1.6, h * 2.0)
end

local function tipOf(holder, side)
  local art = ns.picture(holder, "BORDER", 5, "DecorTip.png")
  art:SetSize(32, 40)
  local right = side == "RIGHT"
  art:SetTexCoord(right and 1 or 0, right and 0 or 1, 0, 1)
  return { art = art, shown = true, fx = ns.climb(holder, "BORDER", 6, "DecorTipFx.png", art, function(t, l, r)
    if right then l, r = r, l end
    t:SetTexCoord(l, r, 0, 1)
  end) }
end

-- `free(side)`: nothing else stands at that end of the bar. `runs()`: a spell is on its way
local function dress(bar, holder, inner, free, runs)
  local fill = bar:GetStatusBarTexture()
  if not fill then return end
  local d = { bar = bar, holder = holder, inner = inner, free = free, runs = runs }
  d.moon = ns.moon(holder, holder, 5, 0)
  d.tips = { LEFT = tipOf(holder, "LEFT"), RIGHT = tipOf(holder, "RIGHT") }
  -- the filled part cuts the smoke: we never have to know how far the spell is
  local clip = CreateFrame("Frame", nil, bar)
  clip:SetFrameLevel(bar:GetFrameLevel() + 1)
  clip:SetClipsChildren(true)
  clip:SetPoint("TOPLEFT", fill, "TOPLEFT")
  clip:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT")
  d.mist = clip:CreateTexture(nil, "ARTWORK")
  d.mist:SetTexture(ns.MEDIA .. "CastMist.png", "REPEAT", "CLAMP")
  d.mist:SetBlendMode("ADD")
  d.mist:SetAlpha(0.5)
  d.mist:SetAllPoints(bar)
  d.front = holder:CreateTexture(nil, "BACKGROUND")
  d.front:SetTexture(ns.MEDIA .. "Glow.png")
  d.front:SetBlendMode("ADD")
  d.front:SetVertexColor(MOON[1], MOON[2], MOON[3])
  d.front:SetAlpha(0.75)
  d.front:SetPoint("CENTER", fill, "RIGHT")
  dressed[#dressed + 1] = d
  local function again() pcall(place, d) end
  bar:HookScript("OnShow", again)
  bar:HookScript("OnSizeChanged", again)
  again()
end

local function tend(now)
  for _, d in ipairs(dressed) do
    if d.bar:IsVisible() then
      local u = now * 0.03 % 1
      d.mist:SetTexCoord(u, u + (d.span or 1), 0, 1)
      local on = d.runs() and true or false
      d.mist:SetShown(on)
      d.front:SetShown(on)
      for side, p in pairs(d.tips) do
        local shown = d.free(side) and true or false
        if p.shown ~= shown then
          p.shown = shown
          ns.showPiece(p, shown)
        end
      end
    end
  end
end

-- ---------------------------------------------------------------- which bars

local function gameBar(bar)
  hooksecurefunc(bar, "UpdateBarFillTexture", gameFill)
  gameFill(bar)
  -- the golden lights of a spell that ends well
  for _, key in ipairs({ "StandardGlow", "EnergyGlow", "Flakes01", "Flakes02", "Flakes03", "Flash" }) do
    local t = bar[key]
    if type(t) == "table" and t.SetDesaturated then
      t:SetDesaturated(true)
      t:SetVertexColor(MOON[1], MOON[2], MOON[3])
    end
  end
  -- the frame of the game is drawn by the bar itself: ours stands just over it
  local holder = CreateFrame("Frame", nil, bar)
  holder:SetAllPoints(bar)
  holder:SetFrameLevel(bar:GetFrameLevel() + 2)
  dress(bar, holder, -1, function(side)
    if bar.classicStyleCastBar then return false end
    local other = side == "LEFT" and bar.Icon or side == "RIGHT" and bar.CastTimeText
    return not (other and other:IsShown())
  end, function() return bar.Spark and bar.Spark:IsShown() end)
end

local function flareBar(holder)
  local bar = holder.Cast
  ns.castFill(bar)
  dress(bar, bar.Border, 3, function() return true end, function() return not bar.flashing end)
end

ns.atLogin(function()
  if not ns.skins then return end
  -- FlareUI may draw its bar a moment after us
  local waiting = { PlayerCastingBarFrame = gameBar, OverlayPlayerCastingBarFrame = gameBar, FlareUI_UF_PlayerCastBar = flareBar }
  ns.every(function(now)
    if next(waiting) and not InCombatLockdown() then
      for name, how in pairs(waiting) do
        local f = _G[name]
        local ready = f and (how == gameBar and f.UpdateBarFillTexture or how == flareBar and f.Cast and f.Cast.Border)
        if ready and not f:IsForbidden() then
          waiting[name] = nil -- (allowed while pairs runs)
          local ok, problem = pcall(how, f)
          if not ok then geterrorhandler()(problem) end
        end
      end
    end
    tend(now)
  end)
end)
