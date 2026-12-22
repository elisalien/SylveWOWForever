-- Sylve: the tooltips. Night blue background and a silver border, which takes the color of the item.
-- The text, the size and the place of the tooltips stay as the game and the other addons set them.

local _, ns = ...

local TIPS = { "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2", "ItemRefShoppingTooltip1",
  "ItemRefShoppingTooltip2", "EmbeddedItemTooltip", "WorldMapTooltip", "FriendsTooltip", "NamePlateTooltip",
  "GameNoHeaderTooltip", "SmallTextTooltip", "WorldMapCompareTooltip1", "WorldMapCompareTooltip2",
  "QuickKeybindTooltip" }
local SILVER = { 0.66, 0.80, 1.00 }
local tips, hooked = {}, {}

-- grey is the game's border and bronze is FlareUI's: they say nothing. Another color has a meaning
local function plain(r, g, b)
  if type(r) ~= "number" then return true end
  -- the light of the moon that Addons.lua gives to the metals
  if b > 0 and math.abs(r / b - 0.66) < 0.02 and math.abs(g / b - 0.80) < 0.02 then return true end
  if math.abs(r - 0.80) < 0.02 and math.abs(g - 0.60) < 0.02 and math.abs(b - 0.34) < 0.02 then return true end
  return math.abs(r - g) < 0.04 and math.abs(g - b) < 0.04
end

local function color(t, r, g, b)
  if ns.secret(r) or ns.secret(g) or ns.secret(b) or plain(r, g, b) then r, g, b = unpack(t.item or SILVER) end
  t.edge:SetVertexColor(r, g, b)
end

local function dress(tip)
  local metal = tip.NineSlice
  if tip:IsForbidden() or type(metal) ~= "table" or not metal.SetBorderColor then return end
  local t = tips[tip]
  if not t then
    t = { body = tip:CreateTexture(nil, "BACKGROUND", nil, -8), edge = ns.picture(tip, "BORDER", -8, "Tip.png") }
    t.body:SetColorTexture(0.03, 0.05, 0.14, 0.95)
    t.body:SetPoint("TOPLEFT", 3, -3)
    t.body:SetPoint("BOTTOMRIGHT", -3, 3)
    t.edge:SetPoint("TOPLEFT", -2, 2)
    t.edge:SetPoint("BOTTOMRIGHT", 2, -2)
    ns.sliced(t.edge, 14)
    tips[tip] = t
    hooksecurefunc(metal, "SetBorderColor", function(_, r, g, b) color(t, r, g, b) end)
  end
  ns.sharp(t.edge, tip)
  metal:SetAlpha(0)
  -- a tooltip inside another one has no border
  t.body:SetShown(metal:IsShown())
  t.edge:SetShown(metal:IsShown())
  local piece = metal.TopEdge or metal.TopLeftCorner
  if piece then color(t, piece:GetVertexColor()) else color(t) end
end

local function safely(tip)
  local ok, problem = pcall(dress, tip)
  if not ok and not hooked.told then
    hooked.told = true -- once is enough: a tooltip opens all the time
    geterrorhandler()(problem)
  end
end

local function follow()
  for _, name in ipairs(TIPS) do
    local tip = _G[name]
    if type(tip) == "table" and tip.HookScript and not hooked[tip] and not tip:IsForbidden() then
      hooked[tip] = true
      tip:HookScript("OnShow", safely)
      -- some of them (FriendsTooltip) are plain frames, without the signals of a tooltip
      if tip:HasScript("OnTooltipCleared") then
        tip:HookScript("OnTooltipCleared", function()
          local t = tips[tip]
          if t and t.item then t.item = nil color(t) end
        end)
      end
      safely(tip)
    end
  end
end

-- the color of the item, for those who do not have it from the game or FlareUI
local function quality(tip, data)
  local t = tips[tip]
  local id = t and type(data) == "table" and data.id
  if not id or ns.secret(id) or type(id) ~= "number" then return end
  local rank = C_Item and C_Item.GetItemQualityByID and C_Item.GetItemQualityByID(id)
  if ns.secret(rank) or type(rank) ~= "number" or rank < 2 then return end
  local c = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[rank]
  if c then
    t.item = { c.r, c.g, c.b }
    color(t, c.r, c.g, c.b)
  end
end

ns.atLogin(function()
  if not ns.on("tooltips") or ns.mochi("tooltips") then return end
  follow()
  if type(SharedTooltip_SetBackdropStyle) == "function" then
    hooksecurefunc("SharedTooltip_SetBackdropStyle", function(tip) if hooked[tip] then safely(tip) end end)
  end
  if TooltipDataProcessor and Enum and Enum.TooltipDataType then
    TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, function(tip, data) pcall(quality, tip, data) end)
  end
  local watch = CreateFrame("Frame")
  watch:RegisterEvent("ADDON_LOADED")
  watch:SetScript("OnEvent", follow)
end)
