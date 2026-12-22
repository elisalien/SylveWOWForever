-- Sylve: the texts. Copper, orange and yellow become blues that are as easy to read.
--
-- The shades keep their order: yellow gives the lightest blue, copper a silver blue, orange the deepest one, so two
-- texts that differed still differ. Left alone, because their color says something: the classes, the rarity of
-- the items, red, the names over the heads, the raid warnings and the numbers of the fights.
--
-- One hook on the text methods of the game sees every new color; the walk of Addons.lua sees the older texts.

local _, ns = ...

-- the texts of these frames stay, whoever draws them
local ALONE = { "^NamePlate", "^RaidWarning", "^RaidBossEmote", "CombatText", "ScrollingText", "^Ondine" }

local kept -- the colors of the classes and of the rare items
local function meaning(r, g, b)
  if not kept then
    kept = {}
    for _, list in ipairs({ _G.RAID_CLASS_COLORS or {}, _G.CUSTOM_CLASS_COLORS or {} }) do
      for _, c in pairs(list) do
        if type(c) == "table" and type(c.r) == "number" then kept[#kept + 1] = c end
      end
    end
    for rank = 5, 8 do
      local c = _G.ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[rank]
      if c then kept[#kept + 1] = c end
    end
  end
  for _, c in ipairs(kept) do
    if math.abs(c.r - r) < 0.006 and math.abs(c.g - g) < 0.006 and math.abs(c.b - b) < 0.006 then return true end
  end
end

-- 0 is red, 0.5 orange, 1 yellow; nil for a color that is not warm
function ns.warmth(r, g, b, least)
  if ns.secret(r) or ns.secret(g) or ns.secret(b) then return end
  if type(r) ~= "number" or type(g) ~= "number" or type(b) ~= "number" then return end
  if r < g or g <= b or r - b < r * least then return end
  local hue = (g - b) / (r - b)
  if hue < 0.31 or meaning(r, g, b) then return end
  return hue
end

function ns.cool(r, g, b)
  local hue = ns.warmth(r, g, b, 0.2)
  if not hue or r < 0.45 then return end -- dark brown is the ink of the light pages
  local force = math.min(1, (r - b) / r / 0.6)
  local light = 0.55 + 0.45 * r
  return light * (0.92 + (0.36 + 0.38 * hue - 0.92) * force), light * (0.96 + (0.58 + 0.32 * hue - 0.96) * force), light
end

-- ---------------------------------------------------------------- the colors written inside a text

local codes = {}
local function code(whole, hex)
  local new = codes[whole]
  if new == nil then
    new = false
    local r, g, b = tonumber(hex:sub(1, 2), 16), tonumber(hex:sub(3, 4), 16), tonumber(hex:sub(5, 6), 16)
    if r and g and b then
      r, g, b = ns.cool(r / 255, g / 255, b / 255)
      if r then new = ("|cff%02x%02x%02x"):format(r * 255 + 0.5, g * 255 + 0.5, b * 255 + 0.5) end
    end
    codes[whole] = new
  end
  return new or nil
end

local names = {}
local function named(whole, name)
  local new = names[name]
  if new == nil then
    new = false
    local c = _G[name]
    if type(c) == "table" and type(c.r) == "number" then
      local r, g, b = ns.cool(c.r, c.g, c.b)
      if r then new = ("|cff%02x%02x%02x"):format(r * 255 + 0.5, g * 255 + 0.5, b * 255 + 0.5) end
    end
    names[name] = new
  end
  return new or nil
end

function ns.recode(text)
  if ns.secret(text) or type(text) ~= "string" or not text:find("|c", 1, true) then return end
  local new = text:gsub("(|c[fF][fF](%x%x%x%x%x%x))", code):gsub("(|cn([%w_]+):)", named)
  if new ~= text then return new end
end

-- ---------------------------------------------------------------- the texts

local alone = setmetatable({}, { __mode = "k" }) -- frame -> its texts stay
local function stays(f)
  local first, answer, steps = f, nil, 0
  while f and answer == nil and steps < 14 do
    answer = alone[f]
    if answer == nil then
      if f:IsForbidden() then
        answer = true
      else
        local name = f:GetName()
        if not ns.secret(name) and type(name) == "string" then
          for _, pattern in ipairs(ALONE) do
            if name:find(pattern) then answer = true end
          end
        end
        f, steps = f:GetParent(), steps + 1
      end
    end
  end
  answer = answer or false
  if first then alone[first] = answer end
  return answer
end

local function color(text, method, r, g, b, a)
  local nr, ng, nb = ns.cool(r, g, b)
  if nr and not text:IsForbidden() and not stays(text:GetParent()) then text[method](text, nr, ng, nb, a) end
end

local function words(text, new)
  new = ns.recode(new)
  if not new or text:IsForbidden() then return end
  local parent = text:GetParent()
  -- what the player types is not ours
  if not stays(parent) and not (parent and parent:GetObjectType() == "EditBox") then text:SetText(new) end
end

-- a text that was there before us
function ns.recolor(text)
  color(text, "SetTextColor", text:GetTextColor())
  color(text, "SetVertexColor", text:GetVertexColor())
  words(text, text:GetText())
end

ns.atLoad(function()
  if not ns.on("colors") then return end
  ns.colors = true
  local sample = CreateFrame("Frame"):CreateFontString()
  local methods = getmetatable(sample).__index
  -- the level on the game's own unit frames takes its color through the second one
  for _, method in ipairs({ "SetTextColor", "SetVertexColor" }) do
    hooksecurefunc(methods, method, function(text, r, g, b, a) pcall(color, text, method, r, g, b, a) end)
  end
  hooksecurefunc(methods, "SetText", function(text, new) pcall(words, text, new) end)
  hooksecurefunc(methods, "SetFormattedText", function(text) pcall(function() words(text, text:GetText()) end) end)
end)

ns.atLogin(function()
  if not ns.colors then return end
  -- the game's own fonts: every text that has no color of its own follows them
  local ok, list = pcall(GetFonts)
  local function change(font)
    local r, g, b = ns.cool(font:GetTextColor())
    if r then font:SetTextColor(r, g, b) end
  end
  for _, name in ipairs(ok and type(list) == "table" and list or {}) do
    local font = type(name) == "string" and _G[name]
    if type(font) == "table" and font.GetTextColor and not name:find("CombatText") then
      pcall(change, font)
      if font.GetFontObjectForAlphabet then
        for _, alphabet in ipairs({ "roman", "russian" }) do
          local found, member = pcall(font.GetFontObjectForAlphabet, font, alphabet)
          if found and member and member ~= font then pcall(change, member) end
        end
      end
    end
  end
  -- the yellow messages in the middle of the screen are written by the game itself, out of sight of the hooks
  local watch = CreateFrame("Frame")
  watch:RegisterEvent("UI_INFO_MESSAGE")
  watch:SetScript("OnEvent", function(_, _, kind)
    C_Timer.After(0, function()
      pcall(function()
        local text = UIErrorsFrame:GetFontStringByID(kind)
        if text then ns.recolor(text) end
      end)
    end)
  end)
end)
