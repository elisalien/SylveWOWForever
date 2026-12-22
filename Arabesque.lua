-- Sylve: the ornaments on the thin border of a window, and the light that climbs in their stems.
--
-- A small arabesque in each corner, a bud in the middle of the sides, the moon on top; between them only the line
-- stays, so the window can breathe. Nothing is ever stretched.

local _, ns = ...
local MEDIA = ns.MEDIA

-- a picture turned for a side: u runs along the side, v goes from the outside to the inside
local function lay(t, side, u1, u2)
  if side == "TOP" then t:SetTexCoord(u1, 0, u1, 1, u2, 0, u2, 1)
  elseif side == "BOTTOM" then t:SetTexCoord(u1, 1, u1, 0, u2, 1, u2, 0)
  elseif side == "LEFT" then t:SetTexCoord(u1, 0, u2, 0, u1, 1, u2, 1)
  else t:SetTexCoord(u1, 1, u2, 1, u1, 0, u2, 0) end
end

-- Three pictures of light side by side in one file; they fade one after the other and the light seems to climb.
-- The game does it alone. `turn(t, from, to)` gives the picture its place in the file.
function ns.climb(parent, layer, order, file, over, turn)
  local list, start = {}, math.random() * 8
  for i = 0, 2 do
    local t = parent:CreateTexture(nil, layer, nil, order)
    t.ignoreInLayout = true
    t:SetTexture(MEDIA .. file, "CLAMP", "CLAMP")
    turn(t, i / 3, (i + 1) / 3)
    t:SetBlendMode("ADD")
    t:SetAllPoints(over)
    t:SetAlpha(0)
    local group = t:CreateAnimationGroup()
    group:SetLooping("REPEAT")
    for step = 1, 2 do
      local a = group:CreateAnimation("Alpha")
      a:SetOrder(step)
      a:SetFromAlpha(step == 1 and 0 or 0.85)
      a:SetToAlpha(step == 1 and 0.85 or 0)
      a:SetDuration(1.8)
      a:SetSmoothing("IN_OUT")
      if step == 1 then a:SetStartDelay(i * 1.5) else a:SetEndDelay(4.4 - i * 1.5) end
    end
    group:Play(false, start)
    list[#list + 1] = t
  end
  return list
end

local CORNERS = { { "TOPLEFT", false, false }, { "TOPRIGHT", true, false }, { "BOTTOMLEFT", false, true }, { "BOTTOMRIGHT", true, true } }

local function mirrored(x, y)
  return function(t, l, r)
    if x then l, r = r, l end
    t:SetTexCoord(l, r, y and 1 or 0, y and 0 or 1)
  end
end

-- the pictures of the four corners: `depth` pixels of them stay outside
function ns.corners(parent, over, order, file, size, depth)
  local list = {}
  for _, c in ipairs(CORNERS) do
    local art = ns.picture(parent, "BORDER", order, file .. ".png")
    local turn = mirrored(c[2], c[3])
    art:SetSize(size, size)
    turn(art, 0, 1)
    art:SetPoint(c[1], over, c[1], c[2] and depth or -depth, c[3] and -depth or depth)
    list[#list + 1] = { art = art, point = c[1], x = c[2], y = c[3],
      fx = ns.climb(parent, "BORDER", order + 1, file .. "Fx.png", art, turn) }
  end
  return list
end

-- the middle of one side
function ns.bud(parent, over, order, side, depth)
  local flat = side == "TOP" or side == "BOTTOM"
  local out = (side == "TOP" or side == "RIGHT") and depth or -depth
  local art = ns.picture(parent, "BORDER", order, "DecorBud.png")
  art:SetSize(flat and 64 or 32, flat and 32 or 64)
  art:SetPoint(side, over, side, flat and 0 or out, flat and out or 0)
  lay(art, side, 0, 1)
  return { art = art, fx = ns.climb(parent, "BORDER", order + 1, "DecorBudFx.png", art, function(t, l, r) lay(t, side, l, r) end) }
end

function ns.moon(parent, over, order, y)
  local art = ns.picture(parent, "BORDER", order, "DecorMoon.png")
  art:SetSize(128, 48)
  art:SetPoint("BOTTOM", over, "TOP", 0, y)
  return { art = art, fx = ns.climb(parent, "BORDER", order + 1, "DecorMoonFx.png", art, mirrored()) }
end

local function show(piece, shown)
  piece.art:SetShown(shown)
  for _, t in ipairs(piece.fx) do t:SetShown(shown) end
end
ns.showPiece = show

-- the ornaments round `over`, whose border runs 6 pixels inside it. `bare`: the corners alone, for the windows full of
-- small things like the bags. Call fit() again when the size changes
function ns.arabesque(parent, over, bare)
  local a = { corners = ns.corners(parent, over, 4, "DecorCorner", 64, 6), buds = {} }
  if not bare then
    for _, side in ipairs({ "BOTTOM", "LEFT", "RIGHT" }) do a.buds[side] = ns.bud(parent, over, 2, side, 15) end
    a.moon = ns.moon(parent, over, 2, -19)
  end

  function a.fit()
    local w, h = over:GetSize()
    if ns.secret(w) or ns.secret(h) or type(w) ~= "number" or w <= 0 or h <= 0 then return end
    local k
    for _, p in ipairs(a.corners) do k = ns.sharp(p.art, parent) end
    w, h = w / k, h / k
    -- `face`: a portrait fills the first corner
    for i, p in ipairs(a.corners) do show(p, w >= 150 and h >= 84 and not (i == 1 and a.face)) end
    for side, p in pairs(a.buds) do
      ns.sharp(p.art, parent)
      show(p, side == "BOTTOM" and w >= 220 and h >= 84 or side ~= "BOTTOM" and h >= 200)
    end
    if a.moon then
      ns.sharp(a.moon.art, parent)
      show(a.moon, w >= 220)
    end
  end
  a.fit()
  return a
end
