-- Sylve: the windows of the game. A thin silver border with small ornaments, night sky title, forest in the background.
--
-- We put our pictures over the metal and make the metal transparent; the content is not touched. The
-- parchment of the quests, letters and books stays: dark text needs a light page. Protected windows
-- and the shop are left alone; the map only gets a border. The windows of the other addons come here through Addons.lua.

local _, ns = ...

local WINDOWS = {
  "CharacterFrame", "InspectFrame", "PlayerSpellsFrame", "ProfessionsFrame", "ProfessionsBookFrame",
  "InspectRecipeFrame", "ProfessionsCustomerOrdersFrame", "ClassTrainerFrame", "FriendsFrame", "SocialUIFrame",
  "RaidParentFrame", "CommunitiesFrame", "ChannelFrame", "PVEFrame", "LFGListingFrame", "LFGBrowseFrame",
  "LFGWhoListFrame", "EncounterJournal", "CollectionsJournal", "TransmogFrame", "DressUpFrame", "MerchantFrame",
  "TradeFrame", "MailFrame", "AuctionHouseFrame", "BankFrame", "PetStableFrame", "ItemSocketingFrame",
  "ItemUpgradeFrame", "ItemInteractionFrame", "MacroFrame", "ClickBindingFrame", "CooldownViewerSettings",
  "TimeManagerFrame", "HelpFrame", "SettingsPanel", "AddonList", "LegacySystemFrame", "GuideFrame",
  "GroupLootHistoryFrame", "LootFrame", "MasterLooterFrame", "ContainerFrameCombinedBags", "ContainerFrame1",
  "ContainerFrame2", "ContainerFrame3", "ContainerFrame4", "ContainerFrame5", "ContainerFrame6",
}
-- windows with a light page and dark text: only their border and title change
local PAPER = { "QuestFrame", "GossipFrame", "QuestLogPopupDetailFrame", "ItemTextFrame", "OpenMailFrame",
  "PetitionFrame", "GuildRegistrarFrame", "TabardFrame" }

-- the bags are full of small pictures already: a plain night, no title picture, no forest, ornaments in the corners only
local BAGS = { "^Baganator", "^ContainerFrame", "^BankFrame", "^Bagnon", "^AdiBags" }
local function isBag(f)
  local name = f:GetName()
  if ns.secret(name) or type(name) ~= "string" then return false end
  for _, pattern in ipairs(BAGS) do
    if name:find(pattern) then return true end
  end
  return false
end

local MOON = { 0.50, 0.66, 0.96 } -- the metal that stays (tabs, inner borders) takes the light of the moon
local dressed, buttons = {}, {}

-- ---------------------------------------------------------------- buttons

local LOOK = { up = "Button_up_feerie.png", over = "Button_over_feerie.png",
  down = "Button_down_feerie.png", off = "Button_off_feerie.png" }

local function paint(b)
  local s = buttons[b]
  local look = not b:IsEnabled() and "off" or s.down and "down" or s.over and "over" or "up"
  if look ~= s.look then
    s.look = look
    s.art:SetTexture(ns.MEDIA .. LOOK[look], "CLAMP", "CLAMP", "NEAREST")
  end
  for _, t in ipairs(s.metal) do t:SetAlpha(0) end
end

local function fit(b)
  local s = buttons[b]
  local k = ns.sharp(s.art, b)
  -- the corners never take more than half of a small button
  ns.sliced(s.art, 14, math.max(4, math.min(10, math.floor(b:GetHeight() / k / 2) - 1)))
end

local function dressButton(b, metal)
  if buttons[b] then fit(b) paint(b) return end
  if b:IsForbidden() or b:IsProtected() then return end
  local art = ns.picture(b, "BACKGROUND", 7, LOOK.up)
  art:SetAllPoints(b)
  buttons[b] = { art = art, metal = metal, look = "up" }
  local shine = b.GetHighlightTexture and b:GetHighlightTexture()
  if shine then metal[#metal + 1] = shine end
  fit(b)
  paint(b)
  local function on(script, key, value)
    b:HookScript(script, function(self)
      if key then buttons[self][key] = value end
      paint(self)
    end)
  end
  on("OnEnter", "over", true)
  on("OnLeave", "over", false)
  on("OnMouseDown", "down", true)
  on("OnMouseUp", "down", false)
  on("OnEnable")
  on("OnDisable")
  on("OnShow", "down", false)
end

-- the red buttons of the game, by the keys that their templates give them
local function redButton(b)
  if b:GetObjectType() ~= "Button" then return end
  if b.fitTextWidthPadding and b.Left and b.Middle and b.Right then return { b.Left, b.Middle, b.Right } end
  if type(b.atlasName) == "string" and b.atlasName:find("RedButton") and b.Left and b.Center and b.Right then
    return { b.Left, b.Center, b.Right }
  end
end

local function tint(t)
  if type(t) == "table" and t.SetVertexColor then t:SetVertexColor(MOON[1], MOON[2], MOON[3]) end
end

local function search(f, depth)
  for _, child in ipairs({ f:GetChildren() }) do
    if not child:IsForbidden() then
      local metal = redButton(child)
      if metal then
        dressButton(child, metal)
      elseif type(child.TabTextures) == "table" then
        for _, t in ipairs(child.TabTextures) do tint(t) end
      elseif depth < 5 then
        search(child, depth + 1)
      end
    end
  end
end

-- ---------------------------------------------------------------- pictures

local function body(f, over, x1, y1, x2, y2)
  local t = ns.picture(f, "BACKGROUND", -5, "Body_feerie.png", "REPEAT")
  t:SetHorizTile(true)
  t:SetVertTile(true)
  t:SetPoint("TOPLEFT", over, "TOPLEFT", x1, y1)
  t:SetPoint("BOTTOMRIGHT", over, "BOTTOMRIGHT", x2, y2)
  return t
end

local function resize(d)
  local f = d.frame
  local k = ns.sharp(d.root, f)
  if d.body then ns.sharp(d.body, f) end
  if d.ring then ns.sharp(d.ring, d.ring:GetParent()) end
  local w, h = f:GetSize()
  if ns.secret(w) or ns.secret(h) then return end
  w, h = w / k, h / k
  -- the title is 21 units high; the sky keeps its pixels, whatever the width
  if d.title then
    local high = math.min(32, math.floor(21 / k + 0.5))
    d.title:SetHeight(high)
    d.title:SetTexCoord(-26 / 512, (math.max(1, w) - 26) / 512, 0, high / 32) -- the moon rises beside the portrait
  end
  d.vines.fit()
  if d.firs then
    ns.sharp(d.firs, f)
    d.firs:SetShown(w >= 290 and h >= 280)
    d.firs:SetTexCoord(0, math.max(1, w - 8) / 512, 0, 1)
  end
end

local function title(root)
  local t = ns.picture(root, "BACKGROUND", 0, "Title_feerie.png", "REPEAT")
  t:SetPoint("TOPLEFT", root, "TOPLEFT", 5, -5)
  t:SetPoint("TOPRIGHT", root, "TOPRIGHT", -5, -5)
  return t
end

local function line(parent, over)
  local t = ns.picture(parent, "BORDER", 0, "Line_feerie.png")
  t:SetAllPoints(over)
  ns.sliced(t, 16)
  return t
end

-- our own frame, 5 units larger than the window
local function frame(f, level)
  local root = CreateFrame("Frame", nil, f)
  root.ignoreInLayout = true
  root:EnableMouse(false)
  root:SetPoint("TOPLEFT", f, "TOPLEFT", -5, 5)
  root:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", 5, -5)
  root:SetFrameLevel(math.max(level, f:GetFrameLevel()))
  return root
end

local function moonRing(d, portrait)
  d.portrait = portrait.portrait
  d.ring = ns.picture(portrait, "OVERLAY", 7, "Ring_feerie.png")
  d.ring:SetSize(80, 80)
  d.ring:SetPoint("CENTER", d.portrait, "CENTER", 0, 2)
end

-- `foreign`: the window of another addon; Addons.lua has already made its metal transparent
local function dress(f, paper, foreign)
  local metal = type(f.NineSlice) == "table" and f.NineSlice or foreign and f
  local d = dressed[f]
  if not d then
    if f:IsForbidden() or f:IsProtected() or type(metal) ~= "table" or not metal.GetFrameLevel then return end
    d = { frame = f, paper = paper }
    -- over the background, under the portrait and the title text
    local portrait = type(f.PortraitContainer) == "table" and f.PortraitContainer
    local root = frame(f, (portrait and portrait:GetFrameLevel() or metal:GetFrameLevel()) - 1)
    d.root = root
    local bag = isBag(f)
    if not bag then d.title = title(root) end
    d.edge = line(root, root)
    d.vines = ns.arabesque(root, root, bag)
    if bag then
      d.night = f:CreateTexture(nil, "BACKGROUND", nil, -5)
      d.night.ignoreInLayout = true
      d.night:SetColorTexture(0.03, 0.055, 0.14, 0.94)
      d.night:SetPoint("TOPLEFT", f, "TOPLEFT", 2, -2)
      d.night:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -2, 2)
    else
      d.body = body(f, f, 2, -20, -2, 2)
    end
    if not paper and not bag then
      d.firs = ns.picture(f, "BACKGROUND", -4, "Firs_feerie.png", "REPEAT")
      d.firs:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 4, 4)
      d.firs:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -4, 4)
      d.firs:SetHeight(80)
      d.firs:SetAlpha(0.7)
    end
    if portrait and portrait.portrait then moonRing(d, portrait) end
    dressed[f] = d
    root:SetScript("OnSizeChanged", function() resize(d) end)
  end
  if not foreign then metal:SetAlpha(0) end
  ns.fade(f.Bg)
  ns.fade(f.TopTileStreaks)
  local inset = f.Inset
  if type(inset) == "table" then
    if not paper then ns.fade(inset.Bg) end
    if type(inset.NineSlice) == "table" and inset.NineSlice.SetVertexColor then tint(inset.NineSlice) end
  end
  resize(d)
  search(f, 0)
end

-- The map and the quest log. The game protects this window in a fight, so everything is built once, outside of combat,
-- on a frame of our own; none of its functions, sizes or places is touched, nor the map itself.
local function dressMap()
  local border = _G.WorldMapFrame and WorldMapFrame.BorderFrame
  if type(border) ~= "table" or dressed[border] or InCombatLockdown() or border:IsForbidden() then return end
  local metal, portrait = border.NineSlice, border.PortraitContainer
  if type(metal) ~= "table" or type(portrait) ~= "table" or not portrait.portrait then return end
  local d = { frame = border }
  d.root = frame(border, portrait:GetFrameLevel() - 1)
  d.title = title(d.root)
  d.edge = line(d.root, d.root)
  d.vines = ns.arabesque(d.root, d.root)
  moonRing(d, portrait)
  dressed[border] = d
  metal:SetAlpha(0)
  local function again() resize(d) end
  d.root:SetScript("OnSizeChanged", again)
  d.root:SetScript("OnShow", again)
  resize(d)
end

-- the page with the list of the quests, and the page of one quest: a thin line in place of their dark bronze
local logs = {}
local function dressLog()
  local list = _G.QuestMapFrame and QuestMapFrame.QuestsFrame
  if type(list) ~= "table" or InCombatLockdown() then return end
  for _, page in ipairs({ list.ScrollFrame or false, list.DetailsFrame or false }) do
    local border = page and page.BorderFrame
    if type(border) == "table" and not logs[border] and not border:IsForbidden() then
      local edge = line(border, border)
      edge:ClearAllPoints()
      edge:SetPoint("TOPLEFT", border, "TOPLEFT", -2, 2)
      edge:SetPoint("BOTTOMRIGHT", border, "BOTTOMRIGHT", 2, -2)
      ns.fade(border.Border)
      logs[border] = edge
    end
  end
end

local function tendMap()
  dressMap()
  dressLog()
  for border, edge in pairs(logs) do ns.sharp(edge, border) end
end

-- ---------------------------------------------------------------- questions and the Escape menu

-- the small question windows of the other addons
local boxes = {}
local function dressBox(f)
  if f:IsForbidden() or f:IsProtected() then return end
  local d = boxes[f]
  if not d then
    d = { body = body(f, f, 4, -4, -4, 4), edge = ns.picture(f, "BORDER", 0, "Line_feerie.png") }
    d.edge:SetAllPoints(f)
    ns.sliced(d.edge, 16)
    d.vines = ns.arabesque(f, f)
    boxes[f] = d
  end
  ns.sharp(d.body, f)
  ns.sharp(d.edge, f)
  d.vines.fit()
  ns.fade(f.Bg)
  search(f, 0)
end

ns.dressed, ns.dressBox, ns.dressButton, ns.redButton = dressed, dressBox, dressButton, redButton
function ns.dressWindow(f) dress(f, false, true) end

local popups = {}
local function dressPopup(p)
  local bg = p.BG
  if type(bg) ~= "table" or p:IsForbidden() then return end
  local d = popups[p]
  if not d then
    d = { body = body(bg, bg, 4, -4, -4, 4), edge = ns.picture(bg, "BORDER", 0, "Line_feerie.png") }
    d.edge:SetAllPoints(bg)
    ns.sliced(d.edge, 16)
    d.vines = ns.arabesque(bg, bg)
    popups[p] = d
  end
  ns.sharp(d.body, bg)
  ns.sharp(d.edge, bg)
  d.vines.fit()
  ns.fade(bg.Top)
  ns.fade(bg.Bottom)
  local list = { p.ExtraButton }
  for _, b in ipairs(type(p.Buttons) == "table" and p.Buttons or {}) do list[#list + 1] = b end
  for _, b in ipairs(list) do
    if b:GetObjectType() == "Button" then
      dressButton(b, { b:GetNormalTexture(), b:GetPushedTexture(), b:GetDisabledTexture() })
    end
  end
end

local menu
local function dressMenu(f)
  local border, header = f.Border, f.Header
  if type(border) ~= "table" or f:IsForbidden() then return end
  if not menu then
    menu = {}
    menu.metal = { border:GetRegions() }
    menu.body = body(border, border, 6, -6, -6, 6)
    menu.edge = ns.picture(border, "BORDER", 0, "Line_feerie.png")
    menu.edge:SetAllPoints(border)
    ns.sliced(menu.edge, 16)
    menu.vines = ns.arabesque(border, border)
    if type(header) == "table" and header.LeftBG then
      menu.name = ns.picture(header, "BACKGROUND", 0, "Button_over_feerie.png")
      menu.name:SetPoint("TOPLEFT", header, "TOPLEFT", 0, -2)
      menu.name:SetPoint("BOTTOMRIGHT", header, "BOTTOMRIGHT", 0, 5)
      ns.sliced(menu.name, 14, 10)
      for _, t in ipairs({ header.LeftBG, header.RightBG, header.CenterBG }) do menu.metal[#menu.metal + 1] = t end
      menu.moon = ns.moon(header, header, 2, -18)
    end
  end
  for _, t in ipairs(menu.metal) do t:SetAlpha(0) end
  ns.sharp(menu.body, border)
  ns.sharp(menu.edge, border)
  menu.vines.fit()
  if menu.name then
    ns.sharp(menu.name, header)
    ns.sharp(menu.moon.art, header)
    ns.showPiece(menu.vines.moon, false) -- the name of the menu carries the moon
  end
  search(f, 0)
end

-- ---------------------------------------------------------------- when

local hooked = {}
local function follow(name, how)
  local f = _G[name]
  if type(f) ~= "table" or hooked[f] or not f.HookScript then return end
  hooked[f] = true
  local function show()
    local ok, problem = pcall(how, f)
    if not ok then geterrorhandler()(problem) end
  end
  f:HookScript("OnShow", function()
    show()
    C_Timer.After(0, function() if f:IsShown() then show() end end) -- the lists make their buttons late
  end)
  if f:IsShown() then show() end
end

local function followAll()
  for _, name in ipairs(WINDOWS) do follow(name, function(f) dress(f, false) end) end
  for _, name in ipairs(PAPER) do follow(name, function(f) dress(f, true) end) end
  for i = 1, 4 do follow("StaticPopup" .. i, dressPopup) end
  follow("GameMenuFrame", dressMenu)
  local ok, problem = pcall(tendMap)
  if not ok then geterrorhandler()(problem) end
end

local waited = 0
local function tick()
  waited = waited + 1
  -- the map can come late, or during a fight
  if waited % 20 == 0 and not InCombatLockdown() then pcall(tendMap) end
  for f, d in pairs(dressed) do
    -- some windows hide their portrait on some pages
    if d.ring and f:IsVisible() then
      local face = d.portrait:IsVisible() and true or false
      if face ~= d.vines.face then
        d.vines.face = face
        d.ring:SetShown(face)
        d.vines.fit()
      end
    end
  end
end

ns.atLogin(function()
  if not ns.on("windows") then return end
  if ns.mochi("windows") then
    ns.say("MochiKawaii habille déjà les fenêtres. Coupe MochiKawaii pour voir celles de Sylve.",
      "MochiKawaii already dresses the windows. Turn MochiKawaii off to see those of Sylve.")
    return
  end
  ns.windows = true
  followAll()
  ns.every(tick)
  -- many windows come only when they are opened for the first time
  local watch = CreateFrame("Frame")
  watch:RegisterEvent("ADDON_LOADED")
  watch:SetScript("OnEvent", function(_, _, name)
    if type(name) == "string" and name:find("^Blizzard_") then followAll() end
  end)
end)
