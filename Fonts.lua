-- Sylve: an easier and larger text font: Inter, with an l that always has its tail (I, l and 1 differ).
--
-- Two ways to get it, and both respect the other addons:
--   1. it is listed as "Sylve" in the font menus of the addons that use LibSharedMedia
--      (HealKit, FlareUI, Bartender4...): each keeps the font you picked there;
--   2. the game's own text takes it, but only where it still uses the game's own fonts:
--      a text that another addon has already changed is left as it is.
-- The text grows by SylveDB.size points (/sylve taille 0 to 6). Outlines and colours stay. The narrow numbers (stacks, keys) and the fighting numbers stay too.

local ADDON, ns = ...
local TEXT = "Interface\\AddOns\\Sylve\\Fonts\\SylveText-Medium.ttf"
local TITLE = "Interface\\AddOns\\Sylve\\Fonts\\SylveText-SemiBold.ttf"
local GROW, MOST = 2, 6 -- points added to every size; the most one can add

-- the game's font file -> ours. Morpheus, the font of the quest titles, has small letters: a bit smaller
local SWAP = {
  ["fonts\\frizqt__.ttf"] = { file = TEXT, scale = 1 },
  ["fonts\\frizqt___cyr.ttf"] = { file = TEXT, scale = 1 },
  ["fonts\\morpheus.ttf"] = { file = TITLE, scale = 0.9 },
  ["fonts\\morpheus_cyr.ttf"] = { file = TITLE, scale = 0.9 },
}
local CHAT = { file = TEXT, scale = 1 }
local LETTERS = { "roman", "russian" } -- (Korean and Chinese keep the game's fonts)

local function register()
  local lsm = LibStub and LibStub("LibSharedMedia-3.0", true)
  if not lsm then return end
  local alphabets = (lsm.LOCALE_BIT_western or 0) + (lsm.LOCALE_BIT_ruRU or 0)
  if alphabets == 0 then alphabets = nil end
  lsm:Register("font", "Sylve", TEXT, alphabets)
  lsm:Register("font", "Sylve Titres", TITLE, alphabets)
end

local function swapFor(name, file)
  if type(file) ~= "string" then return end
  file = file:gsub("/", "\\"):lower()
  -- the chat is written in Arial Narrow: long lines, so it takes the easier font as well
  if file == "fonts\\arialn.ttf" and name:find("^ChatFont") then return CHAT end
  return SWAP[file]
end

-- everything to change, read before the first change: a font can inherit from another one
local function collect()
  local todo = {}
  local ok, names = pcall(GetFonts)
  if not ok or type(names) ~= "table" then return todo end
  local function add(name, font)
    local file, size, flags = font:GetFont()
    local swap = swapFor(name, file)
    if swap and type(size) == "number" and size > 0 then
      todo[#todo + 1] = { font = font, swap = swap, file = file, size = size, flags = flags or "" }
    end
  end
  for _, name in ipairs(names) do
    local font = type(name) == "string" and _G[name]
    -- the texts over the world and the fighting texts are stretched by the game: they keep their font
    if type(font) == "table" and font.GetFont and font.SetFont
      and not name:find("^SystemFont_World") and not name:find("CombatText") then
      pcall(add, name, font)
      if font.GetFontObjectForAlphabet then
        for _, alphabet in ipairs(LETTERS) do
          local found, member = pcall(font.GetFontObjectForAlphabet, font, alphabet)
          if found and member and member ~= font and member.GetFont then pcall(add, name, member) end
        end
      end
    end
  end
  return todo
end

-- The game loads a font file only when a text on the screen asks for it, and says no until it is in.
-- So two tiny, almost transparent texts ask for ours, and go away once both files are there.
local probes
local function readable()
  if not probes then
    probes = {}
    for i, file in ipairs({ TEXT, TITLE }) do
      local p = UIParent:CreateFontString(nil, "BACKGROUND", "GameFontNormal")
      p:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 2 + i * 4, 2)
      p:SetText(".")
      p:SetAlpha(0.02)
      probes[i] = { text = p, file = file }
    end
  end
  local all = true
  for _, p in ipairs(probes) do
    local ok, answer = pcall(p.text.SetFont, p.text, p.file, 12, "")
    if not ok or answer == false then all = false end
  end
  if all then
    for _, p in ipairs(probes) do p.text:Hide() end
  end
  return all
end

local texts -- the game's texts as they were: { font, swap, file, size, flags }

local function apply()
  if not texts then
    if not readable() then return false end
    texts = collect()
  end
  local on, grow = SylveDB.font ~= false, SylveDB.size or GROW
  for _, t in ipairs(texts) do
    if on then
      pcall(t.font.SetFont, t.font, t.swap.file, t.size * t.swap.scale + grow, t.flags)
    else
      pcall(t.font.SetFont, t.font, t.file, t.size, t.flags)
    end
  end
  if ns.refit then pcall(ns.refit) end -- the boxes that are already open were measured with the old letters
  return true
end

local function start()
  local tries = 0
  local function try()
    tries = tries + 1
    -- quickly at first: the fewer boxes open before our letters are there, the better
    if not apply() and tries < 640 then C_Timer.After(tries < 400 and 0.05 or 0.5, try) end
  end
  try()
end

local say = ns.say

register()

local watch = CreateFrame("Frame")
watch:RegisterEvent("ADDON_LOADED")
watch:SetScript("OnEvent", function(self, _, name)
  if name ~= ADDON then return end
  self:UnregisterEvent("ADDON_LOADED")
  if type(SylveDB) ~= "table" then SylveDB = {} end
  if type(SylveDB.size) ~= "number" then SylveDB.size = nil end
  if SylveDB.font ~= false then start() end
end)

ns.command(function(word, value)
  if word == "police" or word == "font" then
    SylveDB.font = SylveDB.font == false
    start()
    if SylveDB.font then
      say("police Sylve activée.", "Sylve font on.")
    else
      say("police du jeu rétablie.", "game font back.")
    end
  elseif word == "taille" or word == "size" then
    if tonumber(value) then
      SylveDB.size = math.max(0, math.min(MOST, math.floor(tonumber(value) + 0.5)))
      start()
    end
    local size = SylveDB.size or GROW
    say("texte agrandi de " .. size .. " points.", "text larger by " .. size .. " points.")
  else
    return false
  end
  return true
end)
