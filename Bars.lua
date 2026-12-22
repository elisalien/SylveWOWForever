-- Sylve: the action bars. The gryphons become silver volutes with moving smoke, each button gets a
-- silver frame, and a faint moon circle turns very slowly behind the main bar.
--
-- Works on FlareUI's bars, on the game's and on Bartender4's. The buttons are protected: we only add
-- pictures to them, out of combat, and never touch their place, size, icon, keys, cooldown or glow.

local _, ns = ...

-- the gryphons stand over the end of the bar (30 units for FlareUI, 9 for the game); the volutes stop at its side
local FLARE, GAME_ENDS = 30, 9
local caps, slots = {}, {}
local hidden, known = {}, {} -- the metal that our pictures replace
local sigil

local function metal(t)
  if type(t) ~= "table" or not t.SetAlpha or known[t] then return end
  known[t] = true
  hidden[#hidden + 1] = t
end

local function placeCap(c)
  local k = ns.sharp(c.root, c.cap)
  local side = c.right and "BOTTOMLEFT" or "BOTTOMRIGHT"
  c.root:ClearAllPoints()
  c.root:SetPoint(side, c.cap, side, (c.right and 1 or -1) * c.over / k, 2)
end

local function dressCap(cap, right, over)
  if type(cap) ~= "table" or caps[cap] or not cap.Texture then return end
  local root = CreateFrame("Frame", nil, cap)
  root.ignoreInLayout = true
  root:EnableMouse(false)
  root:SetFrameStrata("BACKGROUND") -- behind the chat: its text stays readable
  root:SetSize(256, 128)
  local fx = ns.picture(root, "ARTWORK", 1, "TrailFx_feerie.png")
  local art = ns.picture(root, "ARTWORK", 2, "Trail_feerie.png")
  fx:SetAllPoints()
  art:SetAllPoints()
  if right then art:SetTexCoord(1, 0, 0, 1) end
  caps[cap] = { cap = cap, root = root, fx = fx, right = right, over = over }
  placeCap(caps[cap])
  metal(cap.Texture)
end

local function dressSlot(b)
  if type(b) ~= "table" or not b.CreateTexture or not b.NormalTexture then return end
  local s = slots[b]
  if not s then
    -- under the game's own signals: pressed, active, equipped
    s = ns.picture(b, "OVERLAY", -8, "Slot_feerie.png")
    ns.sliced(s, 16)
    slots[b] = s
    metal(b.NormalTexture)
  end
  ns.sharp(s, b)
  s:ClearAllPoints()
  s:SetPoint("TOPLEFT", b, "TOPLEFT", -1, 1)
  s:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 1, -1)
end

local function dressSigil(bar)
  if sigil or type(bar) ~= "table" or not bar.IsShown or not bar:IsShown() then return end
  local root = CreateFrame("Frame", nil, bar)
  root.ignoreInLayout = true
  root:EnableMouse(false)
  root:SetFrameStrata("BACKGROUND")
  root:SetFrameLevel(0)
  root:SetSize(330, 330)
  root:SetPoint("CENTER", bar, "BOTTOM", 0, 0)
  sigil = root:CreateTexture(nil, "BACKGROUND")
  sigil:SetTexture(ns.MEDIA .. "ManaSigil.png")
  sigil:SetAllPoints()
  sigil:SetAlpha(0.42)
end

local GAME = { "ActionButton", "MultiBarBottomLeftButton", "MultiBarBottomRightButton", "MultiBarRightButton",
  "MultiBarLeftButton", "MultiBar5Button", "MultiBar6Button", "MultiBar7Button" }

local waiting = false
local function dress()
  if InCombatLockdown() then waiting = true return end
  waiting = false
  dressCap(_G.FlareUI_GryphonLeft, false, FLARE)
  dressCap(_G.FlareUI_GryphonRight, true, FLARE)
  local main = _G.MainActionBar
  local ends = main and main.EndCaps
  if ends then
    dressCap(ends.LeftEndCap, false, GAME_ENDS)
    dressCap(ends.RightEndCap, true, GAME_ENDS)
  end
  for _, c in pairs(caps) do placeCap(c) end
  for n = 1, 8 do
    local holder = _G["FlareUI_ActionBar" .. n]
    if type(holder) == "table" then
      metal(holder.borderArt)
      for _, d in ipairs(type(holder.dividers) == "table" and holder.dividers or {}) do metal(d) end
      for i = 1, 12 do dressSlot(_G["FlareUI_ActionBar" .. n .. "Button" .. i]) end
    end
  end
  for _, name in ipairs(GAME) do
    for i = 1, 12 do dressSlot(_G[name .. i]) end
  end
  for i = 1, 180 do dressSlot(_G["BT4Button" .. i]) end
  if main then metal(main.BorderArt) end
  dressSigil(_G.FlareUI_ActionBar1 or main)
end

local checked = 0
local function tick(now)
  for _, c in pairs(caps) do
    if c.root:IsVisible() then ns.cell(c.fx, now, c.right) end
  end
  if sigil and sigil:IsVisible() then sigil:SetRotation(-(now * math.rad(2)) % (2 * math.pi)) end
  -- the bars paint their metal again now and then (page, settings): transparent again
  if now - checked < 0.5 then return end
  checked = now
  for _, t in ipairs(hidden) do
    local a = t:GetAlpha()
    if not ns.secret(a) and a > 0 then t:SetAlpha(0) end
  end
end

ns.atLogin(function()
  if not ns.on("bars") then return end
  ns.every(tick)
  local watch = CreateFrame("Frame")
  for _, event in ipairs({ "PLAYER_ENTERING_WORLD", "UI_SCALE_CHANGED", "DISPLAY_SIZE_CHANGED",
    "EDIT_MODE_LAYOUTS_UPDATED", "PLAYER_REGEN_ENABLED" }) do
    pcall(watch.RegisterEvent, watch, event)
  end
  watch:SetScript("OnEvent", function(_, event)
    if event ~= "PLAYER_REGEN_ENABLED" then
      C_Timer.After(1, dress) -- the bars take their place first
    elseif waiting then
      dress()
    end
  end)
  C_Timer.After(1, dress)
  C_Timer.After(5, dress)
end)
