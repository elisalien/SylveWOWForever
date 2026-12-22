-- Sylve: no text may come out of its box.
--
-- The game measures a text once, when it opens a help bubble or a dialog. If our larger font arrives after that, or
-- grows with /sylve size, the box keeps the height of the old text. Here we look at the open boxes ten times a second
-- and make the ones that are too low higher. We only call SetHeight: nothing is written in the tables of the game.

local _, ns = ...

local MARGIN = 12 -- left under the last line of a dialog
local TUTORIAL = 40 -- what the game itself adds to the text of a tutorial
local PARTS = { "Text", "ConfirmText", "SubText", "ItemFrame", "insertedFrame", "MoneyFrame", "MoneyInputFrame",
  "EditBox", "Dropdown", "ButtonContainer" }

local function number(v) return not ns.secret(v) and type(v) == "number" and v or nil end

local function free(f)
  return type(f) == "table" and f.IsVisible and not f:IsForbidden() and f:IsVisible() and not f:IsProtected()
end

local function atLeast(f, height)
  local now = number(f:GetHeight())
  if now and height and height > now + 0.5 then f:SetHeight(height) end
end

-- the yellow bubbles: the same sum as HelpTipTemplateMixin:Layout
local function bubble(tip)
  local info, text = tip.info, tip.Text
  if not free(tip) or type(info) ~= "table" or not text then return end
  local height = number(text:GetStringHeight())
  if not height then return end
  local style = HelpTip.Buttons and HelpTip.Buttons[info.buttonStyle or HelpTip.ButtonStyle.None]
  height = height + (HelpTip.verticalPadding or 31) + (style and style.heightAdj or 0)
  local more = tip.appendedFrame
  if more then height = height + (number(more:GetHeight()) or 0) - (info.appendFrameYOffset or 0) end
  atLeast(tip, height)
end

local function tutorial(frame)
  local box = frame.Content
  if not free(box) or not box.Text then return end
  local height = number(box.Text:GetStringHeight())
  if height then atLeast(box, height + TUTORIAL) end
end

-- a dialog hangs from its top and its parts hang one under the other: what counts is the lowest one
local tried = setmetatable({}, { __mode = "k" })
local function dialog(f)
  if not free(f) then tried[f] = nil return end
  local bottom, height = number(f:GetBottom()), number(f:GetHeight())
  if not bottom or not height then return end
  local lowest = bottom + MARGIN
  for _, key in ipairs(PARTS) do
    local part = f[key]
    if type(part) == "table" and part.IsVisible and part:IsVisible() then
      local low = number(part:GetBottom())
      if low and low < lowest then lowest = low end
    end
  end
  local out = bottom - lowest
  if out <= 0.5 then tried[f] = nil return end
  -- a part tied to the bottom goes down with it: growing does not help, so once is enough
  if tried[f] and out >= tried[f] - 0.5 then return end
  tried[f] = out
  f:SetHeight(height + out + MARGIN)
end

local function look()
  local tips = type(HelpTip) == "table" and HelpTip.framePool
  if tips and tips.EnumerateActive then
    for tip in tips:EnumerateActive() do pcall(bubble, tip) end
  end
  local lessons = type(TutorialPointerFrame) == "table" and TutorialPointerFrame.InUseFrames
  if type(lessons) == "table" then
    for _, frame in pairs(lessons) do pcall(tutorial, frame) end
  end
  for i = 1, 4 do
    local f = _G["StaticPopup" .. i]
    if f then pcall(dialog, f) end
  end
end

-- called by Fonts.lua when the letters have just changed: a tooltip measures itself again when it is shown again
function ns.refit()
  look()
  for _, name in ipairs({ "GameTooltip", "ItemRefTooltip" }) do
    local tip = _G[name]
    if free(tip) then pcall(tip.Show, tip) end
  end
end

ns.every(function() pcall(look) end)
