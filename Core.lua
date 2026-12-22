-- Sylve: what the other files share: the settings, the /sylve command, sharp pixels, the slow clock.
--
-- Everywhere we only add pictures and make the game's metal transparent. No frame of the game or of
-- another addon is moved, resized, hidden or given another parent.

local ADDON, ns = ...
local FRENCH = GetLocale() == "frFR"

ns.MEDIA = "Interface\\AddOns\\Sylve\\Media\\"
ns.secret = _G.issecretvalue or function() return false end

function ns.say(fr, en) print("|cff6cd6f4Sylve|r : " .. (FRENCH and fr or en)) end

-- "bars", "windows", "tooltips", "addons" or "colors": on unless the player said no
function ns.on(part) return not (type(SylveDB) == "table" and SylveDB[part] == false) end

-- MochiKawaii draws on the same windows and tooltips. Two skins on one window are unreadable: ours waits
function ns.mochi(part)
  local db = _G.MochiKawaiiDB
  return type(db) == "table" and db.enabled ~= false and db[part] ~= false
    and C_AddOns and C_AddOns.IsAddOnLoaded("MochiKawaii") and true or false
end

-- how many units one pixel of our pictures takes for something shown at this scale:
-- one pixel of the screen, or two or more on the very large screens
local function pixel()
  local _, height = GetPhysicalScreenSize()
  if type(height) ~= "number" or height <= 0 then height = 1080 end
  return 768 / height * math.max(1, math.floor(height / 1080 + 0.5))
end

function ns.sharp(region, parent)
  local scale = parent:GetEffectiveScale()
  if ns.secret(scale) or type(scale) ~= "number" or scale <= 0 then return 1 end
  local k = pixel() / scale
  region:SetScale(k)
  return k
end

function ns.picture(parent, layer, order, file, wrap)
  local t = parent:CreateTexture(nil, layer, nil, order)
  t.ignoreInLayout = true -- the frames that size themselves on their content must not count it
  t:SetTexture(ns.MEDIA .. file, wrap or "CLAMP", wrap or "CLAMP", "NEAREST")
  return t
end

-- a picture whose corners keep their size
function ns.sliced(t, x, y)
  t:SetTextureSliceMargins(x, y or x, x, y or x)
  if Enum and Enum.UITextureSliceMode then t:SetTextureSliceMode(Enum.UITextureSliceMode.Stretched) end
end

function ns.fade(region)
  if type(region) == "table" and region.SetAlpha then region:SetAlpha(0) end
end

-- the animated pictures: 4 x 8 cells, 32 images, 5 each second
function ns.cell(t, now, flip)
  local i = math.floor(now * 5) % 32
  local x, y = (i % 4) / 4, math.floor(i / 4) / 8
  if flip then t:SetTexCoord(x + 0.25, x, y, y + 0.125) else t:SetTexCoord(x, x + 0.25, y, y + 0.125) end
end

-- one clock for everything that moves: ten times a second is enough for slow things
local jobs = {}
function ns.every(job) jobs[#jobs + 1] = job end
local clock, waited = CreateFrame("Frame"), 0
clock:SetScript("OnUpdate", function(_, dt)
  waited = waited + dt
  if waited < 0.1 then return end
  waited = 0
  local now = GetTime()
  for _, job in ipairs(jobs) do job(now) end
end)

-- the parts start when the settings are read and the other addons are in
local starts, commands = {}, {}
function ns.atLogin(start) starts[#starts + 1] = start end
function ns.command(answer) commands[#commands + 1] = answer end

-- atLoad comes before: our settings are read, and the other addons have not drawn their frames yet
local early = {}
function ns.atLoad(start) early[#early + 1] = start end

clock:RegisterEvent("ADDON_LOADED")
clock:RegisterEvent("PLAYER_LOGIN")
clock:SetScript("OnEvent", function(self, event, name)
  if event == "ADDON_LOADED" and name ~= ADDON then return end
  if type(SylveDB) ~= "table" then SylveDB = {} end
  self:UnregisterEvent(event)
  for _, start in ipairs(event == "ADDON_LOADED" and early or starts) do
    local ok, problem = pcall(start)
    if not ok then geterrorhandler()(problem) end
  end
end)

local PARTS = {
  barre = "bars", bar = "bars", fenetres = "windows", ["fenêtres"] = "windows", windows = "windows",
  infobulles = "tooltips", tooltips = "tooltips", addons = "addons", couleurs = "colors", colors = "colors",
}
SLASH_SYLVE1 = "/sylve"
SlashCmdList.SYLVE = function(msg)
  local word, value = strtrim(msg or ""):lower():match("^(%S*)%s*(%S*)")
  for _, answer in ipairs(commands) do
    if answer(word, value) then return end
  end
  local part = PARTS[word]
  if part then
    SylveDB[part] = not ns.on(part)
    if SylveDB[part] then
      ns.say(word .. " : activé. Tape /reload pour le voir.", word .. ": on. Type /reload to see it.")
    else
      ns.say(word .. " : coupé. Tape /reload pour le voir.", word .. ": off. Type /reload to see it.")
    end
    return
  end
  ns.say("/sylve taille 0 à 6 : agrandit le texte. /sylve police, barre, fenetres, infobulles, addons, couleurs : active ou coupe. /sylve mana : montre le halo de mana basse.",
    "/sylve size 0 to 6: larger text. /sylve font, bar, windows, tooltips, addons, colors: turns it on or off. /sylve mana: shows the low mana glow.")
end
