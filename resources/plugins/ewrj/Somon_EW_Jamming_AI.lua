--[[
================================================================================
  SOMON EW JAMMING AI  --  v3.7
  Electronic warfare simulation for DCS World

  Adds a full electronic-warfare layer that DCS does not model: stand-off
  jamming, SAM suppression, missile spoofing, GPS denial, air-launched decoys
  and the counter-measures that fight all of it. Works for AI and human pilots
  alike, on both coalitions, with no F10 menu and no player interaction.

  REQUIREMENTS: none. No MIST, no MOOSE. Pure DCS scripting engine.
  INSTALL: Mission Editor -> Triggers -> MISSION START -> DO SCRIPT FILE.

  Note: DO SCRIPT FILE copies the file into the .miz. If you edit the settings
  you must re-select the file in the trigger, otherwise the old copy keeps
  running.

--------------------------------------------------------------------------------
  UNIT SETUP -- how the script decides what a unit is
--------------------------------------------------------------------------------

  EW aircraft (jammers)
    Detected automatically by type name (EA-18G / Growler), or by naming the
    group with a prefix:
      EWJAM_<name>      standard jammer, uses defaultPod
      EWJAM99_<name>    ALQ-99 pod explicitly
      EWJAM249_<name>   ALQ-249 NGJ pod
    Works for AI and player-crewed aircraft.

  Enemy radio jammers (ground)
    Group name must start with EWGPS_. Nothing else qualifies -- no type name
    or display name matching -- so a SAM, radar or truck can never be mistaken
    for one. These units produce GPS denial, degrade enemy EW aircraft, and
    discriminate air-launched decoys.

  Everything else (SAM sites, SHORAD, ships, decoys, munitions) is recognised
  automatically from its type name.

--------------------------------------------------------------------------------
  FEATURES
--------------------------------------------------------------------------------

  1. DEFENSIVE JAMMING -- spoofing incoming missiles
     Tracks radar-guided missiles at launch (active, semi-active, and radar
     command-guided SAMs such as SA-8/15/19/22). IR and laser weapons are
     ignored, as jamming does not affect them.
     A 5 nm bubble around the EW aircraft is divided into three bands. Each
     missile gets exactly one roll per band, so the chance falls as the missile
     closes -- burn-through is felt rather than asserted. Inside 400 m no roll
     is made at all.
     Only enemy missiles are touched; your own AMRAAMs are never affected.
     Escort jamming: missiles aimed at the jammer or its own group get the full
     chance, missiles aimed at other friendly aircraft inside the bubble get
     75% of it. A Growler knows what is coming at itself from its own RWR; it
     only indirectly detects what is going at someone else.
     A spoofed missile is destroyed with a small explosion effect.

  2. OFFENSIVE JAMMING -- SAM suppression
     Enemy SAM and radar groups within range and line of sight are pushed to
     WEAPON HOLD. The roll is repeated every 5 seconds, so suppression is never
     permanent and a site can come back to OPEN FIRE.
     Range scales with altitude on a radio-horizon model:
       1,000 ft  ~11 nm      20,000 ft  50 nm
       10,000 ft ~35 nm      40,000 ft  ~71 nm
     Suppression is decided per GROUP, not per unit, and with several jammers
     present the best one wins -- they never fight each other.
     Naval SAMs are included.

  3. SAM DIFFICULTY MODEL
     Every known SAM type carries a difficulty multiplier, from 1.4 (SA-2) down
     to 0.35 (S-400). Modern systems are markedly harder to jam. Command posts,
     generators and support trucks are excluded from threat detection.

  4. HARM AND GUIDED-MUNITION LOGIC
     All guided missiles, rockets and guided bombs are tracked, not just HARMs.
     Surface-to-air and air-to-air missiles are excluded, so a SAM never
     mistakes its own missile -- or a passing AMRAAM -- for an anti-radiation
     threat.
     Burn-through: a munition closing on a SAM lowers that site's suppression
     chance, independently of where the jammer is.
     Point defence: within 1 nm a site gets one chance to defend itself and
     destroy the incoming weapon, even while suppressed. Modern systems are
     better at it. The weapon's real target is checked, so the wrong site can
     never shoot down a HARM aimed elsewhere.

  5. ENEMY RADIO JAMMER -- GPS denial
     INS/GPS guided weapons (JDAM, JSOW, SLAM-ER, KAB-500S, JASSM) released
     into a 20 nm bubble around an EWGPS_ unit are pulled off target.
     DCS exposes no way to steer a weapon in flight, so the script predicts the
     impact point, applies a fixed per-weapon bias vector assigned at launch,
     removes the weapon and detonates at the biased point using the weapon's
     own warhead mass. Miss distance is always 100-200 m -- beside the target,
     never somewhere random on the map.
     The decision is taken 3,500 m horizontally from the impact point, so a
     weapon is already off course before its terminal seeker would lock.
     Laser and TV guided weapons are untouched.

  6. ENEMY RADIO JAMMER -- ECCM against EW aircraft
     Inside 40 nm, an EW aircraft loses 10% effectiveness for every 5 nm it
     closes on the jammer, down to a floor:
       38 nm  90%      18 nm  50%       8 nm  30%
       33 nm  80%      13 nm  40%       3 nm  20%
     Additional jammers in range stack (-10%, -7%, -5%, capped at -22%) and
     lower the floor to 15% at two and 10% at three or more.
     Range is slant range, so altitude counts: overhead at 30,000 ft you are
     still ~5 nm away.
     Only EW aircraft are affected. Ordinary aircraft, AI packages and air
     defences are not. Player pilots get threshold-based messages on screen
     (ECM DEGRADED / ECM RESTORED) plus an optional periodic status line.
     AI EW aircraft additionally have their built-in ECM_USING option disabled
     while inside the bubble.

  7. JAMMING POD PROFILES
     DCS does not expose pylon loads, so the pod is chosen by group name.
                          ALQ-99        ALQ-249 NGJ
       simultaneous targets   2              5
       range multiplier       1.00           1.30
       chance multiplier      1.00           1.25
       modern-SAM offset      none           closes 40% of the gap
       ECCM resistance        takes it all   takes 60% of the penalty
     NGJ is far more survivable under enemy jamming and can work several sites
     at once; ALQ-99 must pick its targets. New pods are two lines: add a
     profile and a prefix.

  8. MALD -- air-launched decoys
     Supports the Pixel Pilot Club ADM-160B MALD mod, which overwrites the
     ADM-141A TALD identity (internal name stays ADM_141A, display name becomes
     ADM-160B MALD). Both are matched. The genuine ADM-141B TALD is
     deliberately excluded.
     A MALD is a weapon object, not a unit, so it is caught at launch and its
     position followed in flight. It suppresses SAM groups within 6 nm at low
     individual strength, and is worth half a Growler in the package count
     (capped at two Growlers total, so decoys cannot replace a strike package).
     Swarm effect: each decoy is an independent false target, so the combined
     chance is 1 - (1 - p)^n. Four decoys neutralise most sites; an S-300 needs
     eight or more. Decoy-only suppression is capped at 85% -- a swarm can
     saturate a site but never silence it completely on its own.
     Tracking is aged out after 22.5 minutes (1350 s), and decoys older than
     5 minutes that have left the 100 nm enemy SAM/EWR envelope are culled.

  9. MALD COUNTER-MEASURES
     EWGPS_ units also discriminate decoys. As a MALD closes, it crosses
     elimination bands and gets one roll per band per jammer:
       10 nm  5%      6 nm  20%      2 nm  60%
        8 nm 10%      4 nm  35%      1 nm  90%
     Survivors keep working at full strength -- there is no weakening, only
     elimination. An eliminated decoy is removed silently, with no explosion:
     this is the radar working out that it is not an aircraft, not a shootdown.
     Saturation: the more decoys inside the bubble, the harder discrimination
     becomes, by 1 / (1 + 0.08 * (n - 1)). Twelve decoys halve the jammer's
     elimination rate, so sending them in one stream genuinely beats trickling
     them in.

 10. PACKAGE SUPERIORITY
     Excess = EW aircraft in range minus weighted target sites in range. A
     positive excess multiplies both suppression and spoofing chances.
       full SAM sites   +20 / +35 / +45 / +55 / +60 (cap)
       SHORAD only      +35 / +60 / +80 (cap)
     SHORAD counts as 0.20 of a site and all of them together never exceed one
     site, so a crowd of short-range systems cannot distort the count -- full
     SAM sites are what matter. If any full SAM site is present, its slower
     ladder applies to everything.

 11. ROBUSTNESS
     Three independent loops (offensive 5 s, fast 0.5 s, notify 2 s), each
     wrapped in pcall with rescheduling that survives an error -- a single bad
     tick can never kill the script. All DCS enums are resolved by name with
     numeric fallbacks. Tracked-weapon lists are pruned whether or not a jammer
     is alive. Radius filters compare squared distances to avoid square roots.
     Reloading the script in the same mission cleans up the old event handler.

--------------------------------------------------------------------------------
  SKYNET
--------------------------------------------------------------------------------

  Set useSkynetIntegration = true and the script stops writing ROE entirely, so
  it cannot fight Skynet over the same field. Everything else -- spoofing,
  ECCM, GPS denial, point defence, decoys -- keeps working. Note that SAM
  suppression is what gets disabled, which is a large part of the script.

--------------------------------------------------------------------------------
  DEBUGGING
--------------------------------------------------------------------------------

  debugToScreen shows in-game messages, debugToLog writes to dcs.log. Every
  shot is logged as "SHOT: <typeName> / <displayName>", which is the quickest
  way to confirm what a modded weapon actually reports. On load the script
  lists every radio jammer it found and which coalition it belongs to.

--------------------------------------------------------------------------------
  CREDITS
--------------------------------------------------------------------------------

  Built for the CJS Super Hornet mod (EA-18G Growler) but not dependent on it.
  MALD support targets the Pixel Pilot Club ADM-160B MALD mod.
  Released for the DCS community -- use, modify and redistribute freely.
================================================================================
--]]

-- If the script is loaded a second time in the same mission, clean up the old handler
if _G.EWJam and _G.EWJam.eventHandler then
    pcall(function() world.removeEventHandler(_G.EWJam.eventHandler) end)
end

EWJam = {}
EWJam.version = "3.7.2-retribution"
_G.JammedLaunchers = _G.JammedLaunchers or {}

-- ============ SETTINGS ============
EWJam.settings = {
    -- --- JAMMER DETECTION ---
    -- Lua patterns, write them LOWERCASE (matching is case-insensitive)
    jammerTypePatterns   = { "ea%-18g", "ea18g", "growler" },
    groupNamePrefix      = "EWJAM_",     -- also matched if the group name starts with this ("" = off)
    manualOverrideGroups = {},           -- optional: { "Growler-AI-1" }
    scanHelicopters      = false,        -- also scan helicopters for jammers

    -- --- POD TYPES ---
    -- DCS does not expose pylon loads, so we cannot read which pod is fitted.
    -- The pod is chosen by GROUP NAME:
    --   EWJAM249_...  -> ALQ-249 NGJ
    --   EWJAM99_...   -> ALQ-99 (explicit)
    --   EWJAM_...     -> defaultPod
    -- Aircraft matched by type name also get defaultPod.
    defaultPod           = "ALQ-99",
    podPrefixes          = {
        { prefix = "EWJAM249_", pod = "NGJ"    },
        { prefix = "EWJAM99_",  pod = "ALQ-99" },
    },

    -- --- DEFENSIVE (spoofing incoming missiles) ---
    defensiveRadius  = 9260,   -- m (5 nm) spoof bubble
    spoofChanceFar   = 0.45,   -- spoof chance at the edge of the bubble (far)
    spoofChanceClose = 0.20,   -- spoof chance right on top of us (burn-through)
    spoofBands       = 3,      -- how many bands the bubble is split into (ONE roll per band)
    spoofMinRange    = 400,    -- m, no spoof attempt inside this range (full burn-through)
    escortSpoofFactor = 0.75,  -- chance multiplier for missiles aimed at OTHER
                               -- friendlies in the bubble (own group = 1.0)
    explosionPower   = 15,      -- explosion size when spoofed (kg TNT)

    -- --- OFFENSIVE (SAM suppression) ---
    -- Offensive jamming range scales with ALTITUDE (radio horizon):
    -- R = ref * sqrt(alt / refAlt).  50 nm at 20,000 ft, ~71 nm at 40,000 ft,
    -- ~35 nm at 10,000 ft, ~11 nm at 1,000 ft.
    offRadiusRef         = 92600,  -- m (50 nm) range at the reference altitude
    offRefAlt            = 6096,   -- m (20.000 ft)
    offRadiusMax         = 166680, -- m (90 nm) ceiling
    offRadiusMin         = 14816,  -- m (8 nm) floor
    offensiveChanceFar   = 0.85,   -- suppression chance at maximum range
    offensiveChanceClose = 0.20,   -- suppression chance right on top of the SAM (burn-through)
    requireLOS           = true,
    includeShips         = true,   -- also suppress naval SAMs

    -- --- MALD (ADM-160) - roving mini jammer ---
    -- A MALD is a WEAPON, not a unit. It is caught at S_EVENT_SHOT and its
    -- position followed in flight. It only does OFFENSIVE suppression (it
    -- protects nobody), at short range and low individual strength.
    maldEnabled       = true,
    -- The PPC MALD mod OVERWRITES the ADM-141A TALD identity: the internal
    -- type name STAYS "ADM_141A" while displayName becomes "ADM-160B MALD".
    -- We match both. The genuine ADM-141B TALD is left untouched by the mod
    -- (chaff-dispensing glider) and is deliberately EXCLUDED here, which is
    -- why the patterns say "adm_141a" and not "adm_141".
    -- Without the mod, ADM_141A is a real TALD; still a decoy, so tracking it
    -- is correct -- it just stays airborne for a much shorter time.
    maldTypePatterns  = { "adm_141a", "adm-141a", "adm141a",
                          "adm_160",  "adm-160",  "adm160", "mald" },
    -- The MALD's Life_Time is 100000 s: the object outlives its flight. To keep
    -- the tracking list from growing without bound it is dropped after this age
    -- (not destroyed -- we just stop tracking), or once older than
    -- maldEnvelopeGraceAge and beyond maldEnvelopeCullRadius of every live
    -- enemy SAM/EWR unit.
    maldMaxTrackAge        = 1350,   -- s (22.5 min)
    maldEnvelopeCullRadius = 185200, -- m (100 nm)
    maldEnvelopeGraceAge   = 300,    -- s (5 min)

    maldRadius        = 11112,  -- m (6 nm)
    maldChance        = 0.25,   -- base suppression chance (scaled by SAM difficulty)
    maldGrowlerWeight = 0.5,    -- how many Growlers it is worth in the package count
    maldForceCap      = 2.0,    -- cap on the total MALD contribution to package force
                                -- (8 decoys must not equal bringing 4 Growlers)
    -- SWARM EFFECT: every MALD in range of the same SAM is a separate false
    -- target. Combined chance = 1 - (1 - single_chance)^count, capped by
    -- maldSwarmCap.
    maldSwarmCap      = 0.85,

    -- --- MALD COUNTER-MEASURES ---
    -- Second role of the EWGPS_ radio jammer, no separate unit needed.
    -- MECHANISM: no weakening. As a MALD closes on the jammer it crosses
    -- elimination bands; survivors keep working at FULL strength. Exactly ONE
    -- roll per (jammer, band) pair per MALD -- rolling every tick in the 0.5 s
    -- loop would wipe them out instantly. An eliminated MALD is removed
    -- SILENTLY with no explosion: this is the radar working out that it is not
    -- an aircraft, not a shootdown.
    -- SATURATION: the more MALDs inside the bubble, the harder discrimination
    -- becomes. Multiplier = 1 / (1 + k * (n - 1)). With k = 0.08:
    --   1 MALD 1.00 | 4 -> 0.81 | 8 -> 0.64 | 12 -> 0.53 | 20 -> 0.40
    -- Tactical consequence: sending the whole salvo in one stream genuinely
    -- beats trickling them in. Set to 0 to disable saturation.
    maldCounterSaturation = 0.08,

    maldCounterEnabled = false,
    maldCounterLadder  = {
        { nm = 10, chance = 0.05 },
        { nm =  8, chance = 0.10 },
        { nm =  6, chance = 0.20 },
        { nm =  4, chance = 0.35 },
        { nm =  2, chance = 0.60 },
        { nm =  1, chance = 0.90 },
    },

    -- --- PACKAGE SUPERIORITY BONUS (force ratio) ---
    -- Excess = EW aircraft in range minus weighted target sites in range.
    -- No bonus if excess <= 0. Applied as a MULTIPLIER: chance * (1 + bonus).
    -- If even one full SAM site is present, its ladder applies to everything.
    -- Affects both offensive suppression and defensive spoofing.
    packageBonusEnabled = true,
    packageLadderSam    = { 0.20, 0.15, 0.10, 0.10, 0.05 },  -- cumulative: 20/35/45/55/60
    packageCapSam       = 0.60,
    packageLadderShorad = { 0.35, 0.25, 0.20 },              -- cumulative: 35/60/80
    packageCapShorad    = 0.80,
    -- SHORAD counts for little in the site tally: each is worth
    -- shoradSiteWeight and ALL OF THEM TOGETHER never exceed shoradSiteCap
    -- sites. Full SAM sites are what decide the ratio; a crowd of short-range
    -- systems cannot distort it.
    shoradSiteWeight    = 0.20,
    shoradSiteCap       = 1.0,

    -- --- HARM / anti-radiation logic ---
    harmBurnThroughRadius          = 3700,  -- m (~2 nm) suppression weakens if a HARM is closer than this
    harmSuppressionBreakMultiplier = 0.2,   -- suppression multiplier with a HARM at 0 m
    harmPointDefenseRadius         = 1852,  -- m (~1 nm) the site's self-defence window
    harmPointDefenseChanceBase     = 0.15,  -- base self-defence chance (scaled by SAM difficulty)
    harmPointDefenseMaxChance      = 0.60,  -- ceiling

    -- --- TIMING ---
    checkInterval        = 5,    -- offensive loop (s)
    fastInterval         = 0.5,  -- defensive + point-defence loop (s)
    jammerRescanInterval = 10,   -- how often the jammer list is rescanned, in seconds
    samRescanInterval    = 60,   -- how often the SAM cache is refreshed (S_EVENT_DEAD prunes live).
                                 -- 5 = every offensive tick (never stale).
                                 -- Raising it to 10 in a large mission halves
                                 -- the scanning cost but newly spawned SAMs
                                 -- are recognised up to 10 s late.

    -- --- ENEMY RADIO JAMMER (source of ECCM + GPS jamming) ---
    -- DETECTION: ONLY units whose group name STARTS with this prefix count.
    -- No displayName or typeName matching -- false positives are impossible.
    enemyJammerEnabled  = false,
    enemyJammerPrefix   = "EWGPS_",

    -- ECCM range and step model (deliberately simple and verifiable):
    -- no effect beyond 40 nm. Inside, EW effectiveness drops another 10% for
    -- every 5 nm closed: 40->35 nm 90%, 35->30 80% ... 5->0 nm 20%.
    -- Applies ONLY to EW aircraft (Growlers). No other aircraft or unit is
    -- affected by it.
    jammerRange         = 74080,  -- m (40 nm)
    jammerStepNm        = 5,      -- nm, band width
    jammerStepLoss      = 0.10,   -- effectiveness lost per step
    -- MULTIPLE JAMMERS: every ADDITIONAL jammer within 40 nm adds a fixed
    -- penalty, with diminishing returns, and the floor drops too -- otherwise
    -- extra jammers would be pointless up close. Jammers further out do not
    -- count: spread them for coverage, stack them for depth.
    jammerCountLadder  = { 0.10, 0.07, 0.05 },   -- extra penalty from the 2nd, 3rd, 4th+ jammer
    jammerCountCap     = 0.22,                   -- cap on the total extra penalty
    jammerFloorByCount = { 0.20, 0.15, 0.10 },   -- floor with 1 / 2 / 3+ jammers

    -- GPS jamming uses its own continuous (non-stepped) curve
    enemyJammerFalloff  = 2.0,
    enemyJammerMinPower = 0.02,

    -- --- GPS GUIDED MUNITION DEVIATION ---
    gpsJamEnabled       = false,
    gpsJamRadius        = 37040,  -- m (20 nm) - fixed, not altitude dependent
    gpsMaxOffset        = 200,    -- m, deviation at the jammer (power = 1)
    gpsMinOffset        = 100,    -- m, deviation at the edge of the bubble (power ~ 0)
    gpsDecisionRange    = 3500,   -- m, decision taken at this HORIZONTAL distance from the target
                                  -- (so the weapon is off course BEFORE terminal lock)
    gpsDecisionAlt      = 3500,   -- m AGL, upper altitude limit for the decision
                                  -- (a high-released bomb must not vanish overhead)
    gpsTerminalAlt      = 900,    -- m AGL, fallback trigger when the target cannot be read
    gpsMinDescentRate   = 20,     -- m/s, minimum descent rate for the ballistic estimate
    gpsDefaultWarhead   = 100,    -- kg

    -- --- ECM DEGRADATION ---
    ecmDegradeEnabled   = true,
    ecmDisableAiEcm     = true,  -- set AI EW aircraft ECM_USING to NEVER in the bubble
    ecmRestoreValue     = 2,     -- value restored on leaving the bubble. The original
                                 -- Mission Editor setting cannot be read back, so we
                                 -- return to a fixed value.
                                 -- (2 = USE_IF_DETECTED_LOCK_BY_RADAR)
    ecmWarnPlayer       = true,  -- show effectiveness messages to the player
    ecmWarnStep         = 10,    -- new message every time degradation rises by 10%
    ecmNotifyInterval   = 2,     -- s, player notification loop (kept short for responsiveness)
    ecmStatusHud        = false, -- periodic "EW STATUS" line
    ecmStatusInterval   = 15,    -- sn
    jammerStartupReport = false, -- list detected radio jammers on load

    -- --- POWER MULTIPLIERS (Retribution plugin.json hooks) ---
    offensivePowerMultiplier = 1.0,
    defensivePowerMultiplier = 1.0,
    missileJamScale          = 1.0,

    -- --- OFFENSIVE MUNITION OVERRIDES ---
    offensiveMunitionPatterns = { "mako_a2g" },

    -- --- MISC ---
    pointDefenseEnabled  = false, -- disabled by default to avoid clashing with Skynet/physical C-RAM
    useSkynetIntegration = false, -- true: Skynet Safe Mode (skip ROE & JammedLaunchers writes)
    debugToScreen        = false, -- on-screen messages
    debugToLog           = true,  -- env.info to dcs.log
    debugShotLog         = false, -- log every S_EVENT_SHOT weapon identity
}

local S = EWJam.settings

-- POD PROFILES
--   rangeMult   : offensive jamming range multiplier
--   chanceMult  : suppression and spoof chance multiplier
--   eccmResist  : HOW MUCH of the enemy radio jammer penalty it takes (1.0 = all)
--   modernComp  : how much of a modern SAM's difficulty gap it closes
--                 (S-300 multiplier 0.45 -> 0.45 + 0.55*modernComp)
--   maxTargets  : how many SAM groups it can suppress at once (0 = unlimited)
EWJam.podProfiles = {
    ["SPJ"]    = { rangeMult = 0.65, chanceMult = 0.70, eccmResist = 1.25,
                   modernComp = 0.00, maxTargets = 1 },
    ["ALQ-99"] = { rangeMult = 1.00, chanceMult = 1.00, eccmResist = 1.00,
                   modernComp = 0.00, maxTargets = 2 },
    ["NGJ"]    = { rangeMult = 1.30, chanceMult = 1.25, eccmResist = 0.60,
                   modernComp = 0.40, maxTargets = 5 },
}

local POD_TIER = { ["SPJ"] = 1, ["ALQ-99"] = 2, ["NGJ"] = 3 }
local function higherPod(a, b)
    if not a then return b end
    if not b then return a end
    return ((POD_TIER[b] or 0) > (POD_TIER[a] or 0)) and b or a
end

local function podProfile(pod)
    return EWJam.podProfiles[pod or ""] or EWJam.podProfiles[S.defaultPod]
        or { rangeMult = 1, chanceMult = 1, eccmResist = 1,
             modernComp = 0, maxTargets = 0 }
end

EWJam.trackedMissiles = {}   -- radar-guided missiles that may be inbound
EWJam.trackedHarms    = {}   -- guided munitions heading for SAMs
EWJam.trackedGps      = {}   -- INS/GPS guided munitions (for deviation)
EWJam.trackedMalds    = {}   -- MALDs in flight (roving mini jammers)

-- ============ DCS ENUMS (resolved by name, numeric fallbacks) ============
local WCAT            = Weapon.Category or {}
local WCAT_MISSILE    = WCAT.MISSILE or 1
local WCAT_ROCKET     = WCAT.ROCKET  or 2
local WCAT_BOMB       = WCAT.BOMB    or 3

local WGUID           = Weapon.GuidanceType or {}
local GUID_RDR_ACTIVE = WGUID.RADAR_ACTIVE       or 3
local GUID_RDR_SEMI   = WGUID.RADAR_SEMI_ACTIVE  or 4
local GUID_RDR_PASS   = WGUID.RADAR_PASSIVE      or 5

local GUID_INS        = WGUID.INS   or 1
local GUID_IR         = WGUID.IR    or 2
local GUID_LASER      = WGUID.LASER or 7

local WMCAT           = Weapon.MissileCategory or {}
local MCAT_SAM        = WMCAT.SAM or 2
local MCAT_AAM        = WMCAT.AAM or 1

local ECM_ID          = (AI.Option.Air.id  and AI.Option.Air.id.ECM_USING)                    or 13
local ECM_NEVER       = (AI.Option.Air.val and AI.Option.Air.val.ECM_USING
                          and AI.Option.Air.val.ECM_USING.NEVER_USE)                            or 0

local ROE_ID_GND   = (AI.Option.Ground.id  and AI.Option.Ground.id.ROE)               or 0
local ROE_GND_HOLD = (AI.Option.Ground.val and AI.Option.Ground.val.ROE.WEAPON_HOLD)  or 4
local ROE_GND_OPEN = (AI.Option.Ground.val and AI.Option.Ground.val.ROE.OPEN_FIRE)    or 2
local ROE_ID_NAV   = (AI.Option.Naval and AI.Option.Naval.id  and AI.Option.Naval.id.ROE)              or ROE_ID_GND
local ROE_NAV_HOLD = (AI.Option.Naval and AI.Option.Naval.val and AI.Option.Naval.val.ROE.WEAPON_HOLD) or ROE_GND_HOLD
local ROE_NAV_OPEN = (AI.Option.Naval and AI.Option.Naval.val and AI.Option.Naval.val.ROE.OPEN_FIRE)   or ROE_GND_OPEN

-- ============ HELPERS ============
local function log(text)
    if S.debugToLog then env.info("[SomonEW] " .. text) end
end

local function debugMsg(text, duration)
    log(text)
    if S.debugToScreen then trigger.action.outText("[SomonEW] " .. text, duration or 6) end
end

local function containsIgnoreCase(str, substr)
    if not str or not substr then return false end
    return str:lower():find(substr:lower(), 1, true) ~= nil
end

-- sqrt is expensive in radius filters: compare squared distances first and
-- only compute the real distance for what is actually inside.
local function dist3DSq(p1, p2)
    if not p1 or not p2 then return math.huge end
    local dx, dy, dz = p1.x - p2.x, p1.y - p2.y, p1.z - p2.z
    return dx * dx + dy * dy + dz * dz
end

local function dist3D(p1, p2)
    if not p1 or not p2 then return math.huge end
    local dx, dy, dz = p1.x - p2.x, p1.y - p2.y, p1.z - p2.z
    return math.sqrt(dx * dx + dy * dy + dz * dz)
end

local function alive(obj)
    if not obj then return false end
    local ok, res = pcall(function() return obj:isExist() end)
    return ok and res == true
end

local function hasLOS(fromUnit, toUnit)
    if not S.requireLOS then return true end
    local p1 = fromUnit:getPoint()
    local p2 = toUnit:getPoint()
    p1.y = p1.y + 2   -- antenna height
    p2.y = p2.y + 4   -- SAM radar antenna
    local ok, res = pcall(land.isVisible, p1, p2)
    if not ok then return true end
    return res == true
end

-- ============ SAM RECOGNITION / DIFFICULTY ============
-- match strings are real getTypeName() output (plain text, case-insensitive).
-- Ordered most-specific BEFORE generic substrings.
EWJam.samDifficulty = {
    -- Ultra-modern LORAD / BMD (0.30 - 0.45)
    { match = "CH_THAAD",             multiplier = 0.30 },
    { match = "S-400",                multiplier = 0.35 },
    { match = "SA-21",                multiplier = 0.35 },
    { match = "S-300V4",              multiplier = 0.35 },
    { match = "SA-23",                multiplier = 0.35 },
    { match = "CH_MIM104_LTAMDS",     multiplier = 0.35 },
    { match = "CH_MIM104_ANMPQ65A",   multiplier = 0.38 },
    { match = "CH_MIM104_ANMPQ65",    multiplier = 0.40 },
    { match = "CH_MIM104_ANMPQ53",    multiplier = 0.45 },
    { match = "CH_MIM104",            multiplier = 0.40 },
    { match = "ELM2084_MMR",          multiplier = 0.40 },
    { match = "DAVID_SLING",          multiplier = 0.40 },
    { match = "SAMPT",                multiplier = 0.40 },
    { match = "S-300VM",              multiplier = 0.40 },
    { match = "S-300PMU2",            multiplier = 0.40 },
    { match = "SA-20B",               multiplier = 0.40 },
    { match = "LvS-103",              multiplier = 0.40 },
    { match = "Patriot",              multiplier = 0.40 },
    { match = "S-300PMU1",            multiplier = 0.42 },
    { match = "SA-20",                multiplier = 0.42 },
    { match = "CH_S350",              multiplier = 0.45 },
    { match = "CH_HQ22",              multiplier = 0.45 },
    { match = "S-300PS",              multiplier = 0.45 },
    { match = "S-300V",               multiplier = 0.45 },
    { match = "S-300",                multiplier = 0.45 },

    -- Naval SAMs & Warships (0.38 - 0.85)
    { match = "CH_Arleigh_Burke_III", multiplier = 0.38 },
    { match = "Type055",              multiplier = 0.40 },
    { match = "CH_Arleigh_Burke",     multiplier = 0.42 },
    { match = "CH_Ticonderoga",       multiplier = 0.42 },
    { match = "Type45",               multiplier = 0.42 },
    { match = "CH_F124",              multiplier = 0.42 },
    { match = "USS_Arleigh_Burke",    multiplier = 0.45 },
    { match = "TICONDEROG",           multiplier = 0.45 },
    { match = "Type052D",             multiplier = 0.45 },
    { match = "CH_Type26",            multiplier = 0.45 },
    { match = "CH_Constellation",     multiplier = 0.45 },
    { match = "CH_Admiral_Gorshkov",  multiplier = 0.45 },
    { match = "Type_052C",            multiplier = 0.50 },
    { match = "CH_Type054B",          multiplier = 0.50 },
    { match = "CH_Gremyashchiy",      multiplier = 0.50 },
    { match = "PIOTR",                multiplier = 0.50 },
    { match = "Type_054A",            multiplier = 0.55 },
    { match = "CH_Grigorovich",       multiplier = 0.55 },
    { match = "CH_Steregushchiy",     multiplier = 0.55 },
    { match = "MOSCOW",               multiplier = 0.55 },
    { match = "CVN_7",                multiplier = 0.55 },
    { match = "Type_052B",            multiplier = 0.60 },
    { match = "CH_Karakurt",          multiplier = 0.60 },
    { match = "KUZNECOW",             multiplier = 0.60 },
    { match = "CV_1143_5",            multiplier = 0.60 },
    { match = "Stennis",              multiplier = 0.60 },
    { match = "CH_Type056A",          multiplier = 0.65 },
    { match = "NEUSTRASH",            multiplier = 0.65 },
    { match = "VINSON",               multiplier = 0.65 },
    { match = "REZKY",                multiplier = 0.75 },
    { match = "PERRY",                multiplier = 0.75 },
    { match = "LHA_Tarawa",           multiplier = 0.75 },
    { match = "ALBATROS",             multiplier = 0.80 },
    { match = "CH_Type022",           multiplier = 0.85 },
    { match = "MOLNIYA",              multiplier = 0.85 },
    { match = "Forrestal",            multiplier = 0.85 },

    -- Modern MERAD (0.50 - 0.80)
    { match = "CHAP_IRISTSLM",        multiplier = 0.50 },
    { match = "CH_SkySabre",          multiplier = 0.50 },
    { match = "IRON_DOME",            multiplier = 0.50 },
    { match = "CH_NASAMS3",           multiplier = 0.55 },
    { match = "CH_BukM3",             multiplier = 0.55 },
    { match = "NASAMS",               multiplier = 0.60 },
    { match = "SA-17",                multiplier = 0.65 },
    { match = "9A310M1-2",            multiplier = 0.65 },
    { match = "UndE23",               multiplier = 0.65 },
    { match = "RBS-98",               multiplier = 0.70 },
    { match = "SA-11 Buk",            multiplier = 0.80 },

    -- SHORAD & C-RAM (0.65 - 1.20)
    { match = "Pantsir_SM",           multiplier = 0.65 },
    { match = "CH_PantsirS2",         multiplier = 0.70 },
    { match = "HQ17A",                multiplier = 0.70 },
    { match = "CH_Skynex",            multiplier = 0.70 },
    { match = "CH_Skyshield",         multiplier = 0.70 },
    { match = "CH_BoxerSkyranger",    multiplier = 0.70 },
    { match = "CH_2S38_LG",           multiplier = 0.70 },
    { match = "CH_2S38",              multiplier = 0.75 },
    { match = "CHAP_PantsirS1",       multiplier = 0.75 },
    { match = "Pantsir",              multiplier = 0.75 },
    { match = "SA-22",                multiplier = 0.75 },
    { match = "CH_TorM2K",            multiplier = 0.75 },
    { match = "CHAP_TorM2",           multiplier = 0.75 },
    { match = "TorM2",                multiplier = 0.75 },
    { match = "CH_Centurion_C_RAM",   multiplier = 0.75 },
    { match = "HEMTT_C-RAM",          multiplier = 0.75 },
    { match = "CH_LD3000",            multiplier = 0.75 },
    { match = "PGL_625",              multiplier = 0.75 },
    { match = "CH_FlaRakRad",         multiplier = 0.80 },
    { match = "LvKv9040",             multiplier = 0.80 },
    { match = "Tor 9A331",            multiplier = 0.85 },
    { match = "CHAP_PGZ09",           multiplier = 0.85 },
    { match = "CH_PGZ09",             multiplier = 0.85 },
    { match = "RBS-90",               multiplier = 0.85 },
    { match = "2S6 Tunguska",         multiplier = 0.90 },
    { match = "HQ-7",                 multiplier = 0.90 },
    { match = "CH_PGZ95",             multiplier = 0.90 },
    { match = "CH_StormerHVM",        multiplier = 0.90 },
    { match = "Roland",               multiplier = 0.95 },
    { match = "Gepard",               multiplier = 0.95 },
    { match = "RBS-70",               multiplier = 0.95 },
    { match = "CH_LAVAD",             multiplier = 0.95 },
    { match = "CH_Wiesel2Ozelot",     multiplier = 0.95 },
    { match = "rapier",               multiplier = 1.05 },
    { match = "CH_ZSU234",            multiplier = 1.15 },
    { match = "ZSU-23-4",             multiplier = 1.15 },
    { match = "Vulcan",               multiplier = 1.20 },
    { match = "CH_9K35",              multiplier = 1.20 },

    -- EWRs (0.55 - 1.15)
    { match = "Nebo-SVU",             multiplier = 0.55 },
    { match = "NEBO-U",               multiplier = 0.65 },
    { match = "55G6 EWR",             multiplier = 0.85 },
    { match = "1L13 EWR",             multiplier = 0.95 },
    { match = "EWR Generic",          multiplier = 1.00 },
    { match = "Dog Ear",              multiplier = 1.05 },
    { match = "P-37",                 multiplier = 1.10 },
    { match = "P14_SR",               multiplier = 1.15 },

    -- Legacy SAMs (1.00 - 1.40)
    { match = "Hawk",                 multiplier = 1.00 },
    { match = "Kub",                  multiplier = 1.10 },
    { match = "Osa 9A33",             multiplier = 1.20 },
    { match = "RPC_5N62V",            multiplier = 1.20 },
    { match = "RLS_19J6",             multiplier = 1.20 },
    { match = "S-200_Launcher",       multiplier = 1.20 },
    { match = "Strela-10M3",          multiplier = 1.20 },
    { match = "Strela-1 9P31",        multiplier = 1.30 },
    { match = "s-125",                multiplier = 1.35 },
    { match = "5p73",                 multiplier = 1.35 },
    { match = "HQ_2",                 multiplier = 1.35 },
    { match = "SNR_75V",              multiplier = 1.40 },
    { match = "ERO_SA2_SNR75",        multiplier = 1.40 },
    { match = "S_75M_Volhov",         multiplier = 1.40 },
    { match = "SON_9",                multiplier = 1.40 },
    { match = "FuMG-401",             multiplier = 1.40 },
    { match = "FuSe-65",              multiplier = 1.40 },
}
EWJam.samDifficultyDefault = 1.0

-- SHORAD classification (selects which package-bonus ladder applies).
-- Any detected threat not in this list counts as a "full SAM site".
EWJam.shoradMatches = {
    "Osa 9A33", "Strela-1 9P31", "Strela-10M3", "CH_9K35", "Tor 9A331", "TorM2",
    "2S6 Tunguska", "Pantsir", "SA-22", "ZSU-23-4", "ZSU_23", "CH_ZSU234",
    "Gepard", "Roland", "Rapier", "Avenger", "Linebacker", "Chaparral", "HQ-7",
    "HQ17A", "PGL_625", "CHAP_PGZ09", "CH_PGZ09", "CH_PGZ95", "CH_LD3000",
    "CH_Centurion_C_RAM", "HEMTT_C-RAM", "CH_BoxerSkyranger", "CH_FlaRakRad",
    "CH_Skynex", "CH_Skyshield", "CH_LAVAD", "LAV-AD", "CH_Wiesel2Ozelot",
    "CH_2S38", "CH_StormerHVM", "LvKv9040", "Vulcan", "SON_9",
    "RBS-70", "RBS-90", "RBS-98", "CH_Type022", "IranFAC", "MOLNIYA",
}

-- Unarmed support units (command post, generator, truck...) are not threats
EWJam.samExclude = {
    "54K6", "5N63", "ATZ", "Ural", "KAMAZ", "GAZ-", "generator",
    " cp", "_cp", "pcp", "epp", "amg", "ecs", "50k6", "9s510", "55k6", "9s457",
}

local function isExcludedType(typeName)
    for _, m in ipairs(EWJam.samExclude) do
        if containsIgnoreCase(typeName, m) then return true end
    end
    return false
end

local function isShoradType(typeName)
    if not typeName then return false end
    for _, m in ipairs(EWJam.shoradMatches) do
        if containsIgnoreCase(typeName, m) then return true end
    end
    return false
end

local function samMultiplier(typeName)
    if not typeName then return EWJam.samDifficultyDefault end
    for _, e in ipairs(EWJam.samDifficulty) do
        if containsIgnoreCase(typeName, e.match) then return e.multiplier end
    end
    return EWJam.samDifficultyDefault
end

local function isSamThreatType(typeName)
    if not typeName or typeName == "" then return false end
    if isExcludedType(typeName) then return false end
    for _, e in ipairs(EWJam.samDifficulty) do
        if containsIgnoreCase(typeName, e.match) then return true end
    end
    for _, marker in ipairs({ "SNR", "RADAR", "SA-", "SAM " }) do
        if containsIgnoreCase(typeName, marker) then return true end
    end
    return false
end

local function unitHasRadarSensor(unit)
    if not unit or not unit.hasSensors then return false end
    local radarType = Unit and Unit.SensorType and Unit.SensorType.RADAR
    local asType = Unit and Unit.SensorType and Unit.SensorType.AS
    if radarType then
        local ok, res = pcall(function() return unit:hasSensors(radarType) end)
        if ok and res == true then return true end
    end
    if asType then
        local ok, res = pcall(function() return unit:hasSensors(asType) end)
        if ok and res == true then return true end
    end
    return false
end

local function unitHasAttr(unit, attr)
    if not unit or not unit.hasAttribute then return false end
    local ok, res = pcall(function() return unit:hasAttribute(attr) end)
    return ok and res == true
end

local function isSamThreatUnit(unit)
    if not alive(unit) then return false end
    local ok, typeName = pcall(function() return unit:getTypeName() end)
    if not ok or not typeName or typeName == "" then return false end
    if isExcludedType(typeName) then return false end
    for _, e in ipairs(EWJam.samDifficulty) do
        if containsIgnoreCase(typeName, e.match) then return true end
    end
    for _, attr in ipairs({ "SAM SR", "SAM TR", "EWR", "Armed ships", "Cruisers", "Destroyers", "Frigates", "Corvettes" }) do
        if unitHasAttr(unit, attr) then return true end
    end
    if unitHasAttr(unit, "SAM LL") or unitHasAttr(unit, "SAM related") or unitHasAttr(unit, "Air Defence") then
        if unitHasRadarSensor(unit) then return true end
    end
    if unitHasRadarSensor(unit) then return true end
    return isSamThreatType(typeName)
end
EWJam.isSamThreatType = isSamThreatType
EWJam.isSamThreatUnit = isSamThreatUnit
EWJam.samMultiplier   = samMultiplier
EWJam.isShoradType    = isShoradType

local function enemyOf(side)
    if side == coalition.side.BLUE then return coalition.side.RED end
    if side == coalition.side.RED  then return coalition.side.BLUE end
    return nil
end

-- ============ JAMMER SCANNING (cached) ============
local function matchesJammerType(typeName)
    if not typeName then return false end
    local lower = typeName:lower()
    for _, pat in ipairs(S.jammerTypePatterns) do
        if lower:find(pat) then return true end
    end
    return false
end

-- Resolves the pod type from the group name or type name. Pod prefixes are
-- checked FIRST: "EWJAM249_G1" does not match the groupNamePrefix "EWJAM_"
-- test, so this order matters -- otherwise NGJ groups would never be detected.
local function jammerPodFor(groupName, typeName)
    if groupName then
        for _, e in ipairs(S.podPrefixes or {}) do
            if groupName:sub(1, #e.prefix) == e.prefix then return e.pod end
        end
        if S.groupNamePrefix ~= "" and
           groupName:sub(1, #S.groupNamePrefix) == S.groupNamePrefix then
            return S.defaultPod
        end
    end
    if matchesJammerType(typeName) then return S.defaultPod end
    return nil
end

EWJam.podByUnit       = {}
EWJam.registeredUnits = {}   -- [unitName] = { canDefensive = bool, canOffensive = bool, pod = str }

local jammerCache, lastJammerScan = {}, -99999

function EWJam.registerUnit(unitName, opts)
    if not unitName or unitName == "" then return end
    opts = opts or {}
    local rec = EWJam.registeredUnits[unitName] or {
        canDefensive = nil,
        canOffensive = nil,
        pod = nil,
    }
    if opts.canDefensive ~= nil then rec.canDefensive = (opts.canDefensive == true) end
    if opts.canOffensive ~= nil then rec.canOffensive = (opts.canOffensive == true) end
    if opts.pod ~= nil then rec.pod = higherPod(rec.pod, opts.pod) end
    EWJam.registeredUnits[unitName] = rec
    lastJammerScan = -99999
end

local function scanForJammerUnits()
    local found, byName = {}, {}

    local cats = { Group.Category.AIRPLANE }
    if S.scanHelicopters then cats[#cats + 1] = Group.Category.HELICOPTER end

    local function addUnit(u, pod, canDef, canOff)
        if not alive(u) or u:getLife() <= 0 then return end
        local uName = u:getName()
        local existing = byName[uName]
        if existing then
            existing.pod = higherPod(existing.pod, pod)
            existing.canDefensive = existing.canDefensive or (canDef == true)
            existing.canOffensive = existing.canOffensive or (canOff == true)
            EWJam.podByUnit[uName] = existing.pod
            return
        end
        pod = pod or S.defaultPod
        EWJam.podByUnit[uName] = pod
        local okp, pn = pcall(function() return u:getPlayerName() end)
        local entry = {
            unit         = u,
            pod          = pod,
            canDefensive = (canDef == true),
            canOffensive = (canOff == true),
            isPlayer     = (okp and pn ~= nil) or false,
        }
        byName[uName] = entry
        found[#found + 1] = entry
    end

    for _, side in ipairs({ coalition.side.BLUE, coalition.side.RED }) do
        for _, cat in ipairs(cats) do
            for _, grp in ipairs(coalition.getGroups(side, cat) or {}) do
                if alive(grp) then
                    local gName = grp:getName()
                    for _, u in ipairs(grp:getUnits() or {}) do
                        if alive(u) then
                            local pod = jammerPodFor(gName, u:getTypeName())
                            if pod then addUnit(u, pod, true, true) end
                        end
                    end
                end
            end
        end
    end

    -- manual override (OUTSIDE the coalition loop, evaluated once)
    for _, gName in ipairs(S.manualOverrideGroups) do
        local grp = Group.getByName(gName)
        if alive(grp) then
            local pod = jammerPodFor(gName, nil) or S.defaultPod
            for _, u in ipairs(grp:getUnits() or {}) do addUnit(u, pod, true, true) end
        end
    end

    -- dynamic per-unit registry (Retribution ewrj_config.lua shim).
    -- Explicit registry entries override auto-detected flags so stopEWjamm() /
    -- stopIAdefjamming() work even on Growler / EWJAM_* / manualOverrideGroups units.
    for uName, rec in pairs(EWJam.registeredUnits) do
        local existing = byName[uName]
        if existing then
            if rec.canDefensive ~= nil then
                existing.canDefensive = (rec.canDefensive == true)
            end
            if rec.canOffensive ~= nil then
                existing.canOffensive = (rec.canOffensive == true)
            end
            if rec.pod then
                existing.pod = higherPod(existing.pod, rec.pod)
                EWJam.podByUnit[uName] = existing.pod
            end
        elseif rec.canDefensive == true or rec.canOffensive == true then
            local u = Unit.getByName(uName)
            if alive(u) then
                addUnit(u, rec.pod or "SPJ", rec.canDefensive == true, rec.canOffensive == true)
            end
        end
    end

    return found
end

local function getJammers(now)
    if now - lastJammerScan >= S.jammerRescanInterval then
        jammerCache = scanForJammerUnits()
        lastJammerScan = now
    end
    local live = {}
    for _, e in ipairs(jammerCache) do
        if alive(e.unit) and e.unit:getLife() > 0 then live[#live + 1] = e end
    end
    return live
end

-- ============ SAM CACHE (used by point defence) ============
-- Refreshed on the offensive tick; the fast loop reads it (performance)
EWJam.samCache        = {}   -- [side] = { {unit=, group=}, ... }
EWJam.samGroupsBySide = {}   -- [side] = { [groupName] = { group=, side=, units={...} } }

local lastSamScan = -99999

local function refreshSamCache(now, force)
    if not force and now and (now - lastSamScan) < (S.samRescanInterval or 60) then
        return
    end
    lastSamScan = now or 0
    local cats = { Group.Category.GROUND }
    if S.includeShips then cats[#cats + 1] = Group.Category.SHIP end

    for _, side in ipairs({ coalition.side.BLUE, coalition.side.RED }) do
        local list, byGroup = {}, {}
        for _, cat in ipairs(cats) do
            for _, grp in ipairs(coalition.getGroups(side, cat) or {}) do
                if alive(grp) then
                    local gName = grp:getName()
                    for _, u in ipairs(grp:getUnits() or {}) do
                        if alive(u) and u:getLife() > 0 and isSamThreatUnit(u) then
                            local tn = u:getTypeName()
                            list[#list + 1] = { unit = u, group = grp, groupName = gName, typeName = tn }
                            local rec = byGroup[gName]
                            if not rec then
                                rec = { group = grp, side = side, units = {} }
                                byGroup[gName] = rec
                            end
                            rec.units[#rec.units + 1] = {
                                unit       = u,
                                typeName   = tn,
                                isShorad   = isShoradType(tn),
                                multiplier = samMultiplier(tn),
                            }
                        end
                    end
                end
            end
        end
        EWJam.samCache[side] = list
        EWJam.samGroupsBySide[side] = byGroup
    end
end
EWJam.refreshSamCache = refreshSamCache

-- ============ ENEMY RADIO JAMMER (GPS + ECM) ============
-- The effect is a DOME: power = 1 - (d/R)^falloff over 3D distance, 0..1.
-- Near the centre power is ~1, at the edge 0. A jammer protects ITS OWN area:
-- the affected side is always the jammer's OPPOSING coalition.

EWJam.enemyJammerCache = {}
local lastJammerUnitScan = -99999

-- ONLY the group name prefix. No other criterion: whether a unit is a jammer
-- is entirely up to you, and a SAM, radar or truck can never be caught by
-- accident.
local function looksLikeRadioJammer(_, groupName)
    if not S.enemyJammerEnabled then return false end
    if S.enemyJammerPrefix == "" or not groupName then return false end
    return groupName:sub(1, #S.enemyJammerPrefix) == S.enemyJammerPrefix
end

local function refreshEnemyJammerCache()
    if not S.enemyJammerEnabled then
        EWJam.enemyJammerCache = {}
        return
    end
    local list = {}
    for _, side in ipairs({ coalition.side.BLUE, coalition.side.RED }) do
        for _, grp in ipairs(coalition.getGroups(side, Group.Category.GROUND) or {}) do
            if alive(grp) then
                local gName = grp:getName()
                for _, u in ipairs(grp:getUnits() or {}) do
                    if alive(u) and u:getLife() > 0 and looksLikeRadioJammer(u, gName) then
                        list[#list + 1] = { unit = u, side = side, groupName = gName }
                    end
                end
            end
        end
    end
    EWJam.enemyJammerCache = list
end

local function ensureJammerCache(now)
    if not S.enemyJammerEnabled then return end
    if now - lastJammerUnitScan >= S.jammerRescanInterval then
        refreshEnemyJammerCache()
        lastJammerUnitScan = now
    end
end

-- Highest jamming power (0..1) reaching victimSide from ENEMY radio jammers
local function jammerPowerAt(point, victimSide, R)
    if not S.enemyJammerEnabled or not point or not victimSide then return 0 end
    local best = 0
    for _, e in ipairs(EWJam.enemyJammerCache) do
        if e.side ~= victimSide and alive(e.unit) and e.unit:getLife() > 0 then
            local d = dist3D(point, e.unit:getPoint())
            if d < R then
                local p = 1 - (d / R) ^ S.enemyJammerFalloff
                if p > best then best = p end
            end
        end
    end
    if best < S.enemyJammerMinPower then return 0 end
    return math.min(1, best)
end

-- GPS: fixed-radius continuous curve (the weapon impacts on the ground, so altitude is irrelevant)
local function gpsPowerAt(point, victimSide)
    return jammerPowerAt(point, victimSide, S.gpsJamRadius)
end
EWJam.gpsPowerAt = gpsPowerAt

-- Returns: distance to the nearest enemy jammer (m), its record, and the COUNT IN RANGE
local function nearestEnemyJammer(point, victimSide)
    local bd, be, count = nil, nil, 0
    for _, e in ipairs(EWJam.enemyJammerCache) do
        if e.side ~= victimSide and alive(e.unit) and e.unit:getLife() > 0 then
            local d = dist3D(point, e.unit:getPoint())
            if d <= S.jammerRange then count = count + 1 end
            if not bd or d < bd then bd, be = d, e end
        end
    end
    return bd, be, count
end

-- ECCM STEP MODEL
-- No effect beyond 40 nm. Inside, effectiveness drops by jammerStepLoss (10%)
-- for every jammerStepNm (5 nm) closed.
-- MULTIPLE JAMMERS: each additional jammer in range adds a penalty from
-- jammerCountLadder (2nd -10%, 3rd -7%, 4th+ -5%, total capped at -22%) and
-- lowers the floor (1 jammer 20%, 2 jammers 15%, 3+ jammers 10%).
-- Returns: (effectiveness 0..1, nearest jammer distance in m or nil, step,
--           jammer count)
local function ecmFactorFor(unit)
    if not S.ecmDegradeEnabled then return 1.0, nil, 0, 0 end
    local d, _, count = nearestEnemyJammer(unit:getPoint(), unit:getCoalition())
    if not d or d > S.jammerRange then return 1.0, d, 0, 0 end
    local prof = podProfile(EWJam.podByUnit[unit:getName()])

    local rangeNm = S.jammerRange / 1852
    local nm      = d / 1852
    local steps   = math.floor((rangeNm - nm) / S.jammerStepNm) + 1
    local f       = 1.0 - steps * S.jammerStepLoss

    -- penalty from additional jammers (from the 2nd onwards)
    local ladder = S.jammerCountLadder or {}
    local extra = 0
    for i = 2, count do
        extra = extra + (ladder[i - 1] or ladder[#ladder] or 0)
    end
    extra = math.min(extra, S.jammerCountCap or 0)
    f = f - extra

    -- floor depends on the jammer count
    local floors = S.jammerFloorByCount or { 0.20 }
    local fl = floors[math.min(math.max(count, 1), #floors)]
    f = math.max(fl, math.min(1.0, f))

    -- POD RESISTANCE: the aircraft only takes eccmResist of the penalty.
    -- NGJ at 0.60 turns a 50% degradation into 30% (70% effectiveness, not 50%).
    local degrade = (1.0 - f) * prof.eccmResist
    return math.max(0, math.min(1.0, 1.0 - degrade)), d, steps, count
end

-- ---- disable / restore AI aircraft ECM ----
local ecmDisabledGroups = {}

local function setGroupEcm(grp, disable)
    if not alive(grp) then return end
    local ctrl = grp:getController()
    if not ctrl then return end
    local val = disable and ECM_NEVER or S.ecmRestoreValue
    pcall(function() ctrl:setOption(ECM_ID, val) end)
end

-- Disabling AI ECM applies ONLY to jammer groups (Growler / EWJAM_).
-- Ordinary AI aircraft, air defences and so on are unaffected.
local function updateAiEcm()
    if not (S.enemyJammerEnabled and S.ecmDegradeEnabled and S.ecmDisableAiEcm) then return end
    local affected = {}

    for _, e in ipairs(jammerCache) do
        local u = e.unit
        if alive(u) and u:getLife() > 0 then
            local grp = u:getGroup()
            if alive(grp) then
                local gName = grp:getName()
                local _, d = ecmFactorFor(u)
                if d and d <= S.jammerRange then
                    affected[gName] = true
                    if not ecmDisabledGroups[gName] then
                        setGroupEcm(grp, true)
                        ecmDisabledGroups[gName] = true
                        log(gName .. " inside enemy radio jammer range -> AI ECM DISABLED")
                    end
                end
            end
        end
    end

    local restore = {}
    for gName in pairs(ecmDisabledGroups) do
        if not affected[gName] then restore[#restore + 1] = gName end
    end
    for _, gName in ipairs(restore) do
        local grp = Group.getByName(gName)
        if alive(grp) then
            setGroupEcm(grp, false)
            log(gName .. " outside jammer range -> AI ECM restored")
        end
        ecmDisabledGroups[gName] = nil
    end
end

-- ---- PLAYER NOTIFICATIONS ----
-- ECCM only affects EW aircraft (EWJAM_ prefix or a Growler type name), so
-- notifications only go to players sitting in one. If a player is in an
-- aircraft that is NOT a jammer we say so once rather than staying silent --
-- otherwise "no messages at all" would be ambiguous.
local ecmWarnState = {}

local function playerJammerUnits()
    local out = {}
    for _, e in ipairs(jammerCache) do
        local u = e.unit
        if alive(u) and u:getLife() > 0 then
            local ok, pn = pcall(function() return u:getPlayerName() end)
            if ok and pn then out[#out + 1] = u end
        end
    end
    return out
end

local function otherPlayerAircraft(jammerNames)
    local out = {}
    for _, side in ipairs({ coalition.side.BLUE, coalition.side.RED }) do
        for _, cat in ipairs({ Group.Category.AIRPLANE, Group.Category.HELICOPTER }) do
            for _, grp in ipairs(coalition.getGroups(side, cat) or {}) do
                if alive(grp) then
                    for _, u in ipairs(grp:getUnits() or {}) do
                        if alive(u) and u:getLife() > 0 and not jammerNames[u:getName()] then
                            local ok, pn = pcall(function() return u:getPlayerName() end)
                            if ok and pn then out[#out + 1] = u end
                        end
                    end
                end
            end
        end
    end
    return out
end

local function notifyJammerPlayer(u, now)
    local name = u:getName()
    local f, d, steps, jcount = ecmFactorFor(u)
    local degrade = (1 - f) * 100
    local st = ecmWarnState[name] or { inRange = false, steps = 0, jcount = 0, lastStatus = -99999 }

    if S.ecmWarnPlayer then
        if steps <= 0 then
            if st.inRange then
                trigger.action.outText("[SomonEW] ECM RESTORED -- EW effectiveness 100%", 8)
                st.inRange, st.steps = false, 0
            end
        elseif not st.inRange then
            trigger.action.outText(string.format(
                "[SomonEW] *** ECM DEGRADED ***  %d radio jammer(s), nearest %.1f nm  --  EW effectiveness %.0f%%",
                jcount, d / 1852, f * 100), 12)
            st.inRange, st.steps, st.jcount = true, steps, jcount
        elseif steps > st.steps or (jcount or 0) > (st.jcount or 0) then
            trigger.action.outText(string.format(
                "[SomonEW] ECM DEGRADED  %.1f nm (%d jammers)  --  EW effectiveness %.0f%% (-%.0f%%)",
                d / 1852, jcount, f * 100, degrade), 8)
            st.steps, st.jcount = steps, jcount
        elseif steps < st.steps or (jcount or 0) < (st.jcount or 0) then
            trigger.action.outText(string.format(
                "[SomonEW] ECM recovering  %.1f nm  --  EW effectiveness %.0f%%",
                d / 1852, f * 100), 6)
            st.steps, st.jcount = steps, jcount
        end
    end

    if S.ecmStatusHud and now - st.lastStatus >= S.ecmStatusInterval then
        st.lastStatus = now
        if d then
            trigger.action.outText(string.format(
                "[SomonEW] EW STATUS: effectiveness %.0f%% | %d radio jammer(s) in range, nearest %.1f nm",
                f * 100, jcount, d / 1852), 6)
        else
            trigger.action.outText(string.format(
                "[SomonEW] EW STATUS: effectiveness 100%% | no enemy radio jammer (detected: %d)",
                #EWJam.enemyJammerCache), 6)
        end
    end

    ecmWarnState[name] = st
end

-- The set of player aircraft rarely changes, so scanning every group every
-- 2 s is wasteful. The list is refreshed on the jammerRescanInterval cadence
-- while the evaluation still runs every 2 s.
local playerListCache, lastPlayerScan = nil, -99999

local function runPlayerNotifyTick(now)
    if not S.ecmStatusHud and not (S.ecmWarnPlayer and S.enemyJammerEnabled) then return end
    ensureJammerCache(now)
    if not playerListCache or now - lastPlayerScan >= S.jammerRescanInterval then
        playerListCache = nil
        lastPlayerScan = now
    end

    local jammerNames = {}
    for _, u in ipairs(playerJammerUnits()) do
        jammerNames[u:getName()] = true
        notifyJammerPlayer(u, now)
    end

    -- tell players in non-jammer aircraft ONCE
    if S.ecmStatusHud then
        if not playerListCache then
            playerListCache = otherPlayerAircraft(jammerNames)
        end
        for _, u in ipairs(playerListCache) do
            local name = u:getName()
            local st = ecmWarnState[name]
            if not st then
                ecmWarnState[name] = { inRange = false, steps = 0, lastStatus = now, notJammer = true }
                trigger.action.outText(
                    "[SomonEW] This aircraft is not recognised as an EW jammer -- no ECCM effect. " ..
                    "Name the group with an EWJAM_ prefix to make it one.", 12)
            end
        end
    end
end

-- ---- Detection report on load ----
local function jammerStartupReport()
    if not S.jammerStartupReport then return end
    refreshEnemyJammerCache()
    local n = #EWJam.enemyJammerCache
    if n == 0 then
        debugMsg("no radio jammer found. A jammer group name must start with EWGPS_ " ..
                 "(e.g. EWGPS_Ground-2).", 15)
        return
    end
    local lines = {}
    for _, e in ipairs(EWJam.enemyJammerCache) do
        local sideName = (e.side == coalition.side.BLUE) and "BLUE" or "RED"
        lines[#lines + 1] = string.format("  %s  [%s]", e.groupName, sideName)
    end
    debugMsg(string.format("%d radio jammer(s) detected:\n%s\n(the effect applies to the OPPOSING side)",
        n, table.concat(lines, "\n")), 20)
end

-- ============ MUNITION TRACKING (S_EVENT_SHOT) ============

-- Is this an offensive guided munition heading for a SAM?
-- (not HARM-specific: Maverick / JSOW / Kh-series / guided rockets and bombs)
-- Surface-to-air missiles are excluded up front.
local function isMaldWeapon(weapon)
    if not weapon then return false end
    local names = {}
    local okt, tn = pcall(function() return weapon:getTypeName() end)
    if okt and tn then names[#names + 1] = tn end
    local okd, desc = pcall(function() return weapon:getDesc() end)
    if okd and desc and desc.displayName then names[#names + 1] = desc.displayName end
    for _, n in ipairs(names) do
        for _, pat in ipairs(S.maldTypePatterns) do
            if containsIgnoreCase(n, pat) then return true end
        end
    end
    return false
end

local function isForcedOffensiveMunition(weapon)
    local names = {}
    local okt, tn = pcall(function() return weapon:getTypeName() end)
    if okt and tn then names[#names + 1] = tn end
    local okd, desc = pcall(function() return weapon:getDesc() end)
    if okd and desc and desc.displayName then names[#names + 1] = desc.displayName end
    for _, n in ipairs(names) do
        for _, pat in ipairs(S.offensiveMunitionPatterns or {}) do
            if containsIgnoreCase(n, pat) then return true end
        end
    end
    return false
end

local function isOffensiveMunition(weapon)
    if isForcedOffensiveMunition(weapon) then return true end
    local ok, desc = pcall(function() return weapon:getDesc() end)
    if not ok or not desc then return false end

    -- Surface-to-air and air-to-air missiles are NEVER counted as munitions
    -- heading for a SAM. AAMs used to end up in this list: an AMRAAM passing
    -- within 2 nm of a site triggered burn-through, and within 1 nm the site's
    -- point-defence roll could destroy it.
    if desc.missileCategory
       and (desc.missileCategory == MCAT_SAM or desc.missileCategory == MCAT_AAM) then
        return false
    end

    -- A MALD is a DECOY, not an anti-radiation weapon. In the HARM list a MALD
    -- sitting on top of a SAM triggered burn-through and lowered ITS OWN
    -- suppression.
    if isMaldWeapon(weapon) then return false end

    if desc.category == WCAT_MISSILE or desc.category == WCAT_ROCKET then
        return true
    end
    if desc.category == WCAT_BOMB and desc.guidance then
        return true    -- guided bomb (JDAM/GBU)
    end
    return false
end

local suppressedGroups = {}   -- [groupName] = true

local function pruneDeadFromSamCache(deadObj)
    if not deadObj then return end
    local okc, side = pcall(function() return deadObj:getCoalition() end)
    local okn, deadName = pcall(function() return deadObj:getName() end)
    local sides = (okc and side and { side }) or { coalition.side.BLUE, coalition.side.RED }
    for _, s in ipairs(sides) do
        local flat = EWJam.samCache[s]
        if flat then
            local kept = {}
            for _, rec in ipairs(flat) do
                local aliveUnit = alive(rec.unit) and rec.unit:getLife() > 0
                local isDead = okn and deadName and rec.unit.getName and alive(rec.unit) and rec.unit:getName() == deadName
                if aliveUnit and not isDead then
                    kept[#kept + 1] = rec
                end
            end
            EWJam.samCache[s] = kept
        end
        local byGroup = EWJam.samGroupsBySide[s]
        if byGroup then
            for gName, grec in pairs(byGroup) do
                local kept = {}
                for _, urec in ipairs(grec.units) do
                    local aliveUnit = alive(urec.unit) and urec.unit:getLife() > 0
                    local isDead = okn and deadName and urec.unit.getName and alive(urec.unit) and urec.unit:getName() == deadName
                    if aliveUnit and not isDead then
                        kept[#kept + 1] = urec
                    end
                end
                if #kept == 0 then
                    byGroup[gName] = nil
                    if suppressedGroups[gName] then
                        suppressedGroups[gName] = nil
                        if _G.JammedLaunchers then _G.JammedLaunchers[gName] = nil end
                    end
                else
                    grec.units = kept
                end
            end
        end
    end
end

local jamEventHandler = {}
function jamEventHandler:onEvent(event)
    if not event then return end
    if event.id == world.event.S_EVENT_DEAD then
        pcall(pruneDeadFromSamCache, event.initiator)
        return
    elseif event.id == world.event.S_EVENT_BIRTH then
        local init = event.initiator
        if init and init.getName then
            local okn, name = pcall(function() return init:getName() end)
            if okn and name and EWJam.registeredUnits[name] then
                lastJammerScan = -99999
            end
        end
        return
    elseif event.id ~= world.event.S_EVENT_SHOT then
        return
    end
    local w = event.weapon
    if not alive(w) then return end

    local ok, desc = pcall(function() return w:getDesc() end)
    if not ok then return end

    local shooterCoalition
    if event.initiator and event.initiator.getCoalition then
        local ok2, c = pcall(function() return event.initiator:getCoalition() end)
        if ok2 then shooterCoalition = c end
    end

    local forcedOffensive = isForcedOffensiveMunition(w)

    -- 1) radar-guided missiles that could be coming at us (active + semi-active)
    local jammable = false
    if not forcedOffensive and desc and desc.guidance then
        if desc.guidance == GUID_RDR_ACTIVE or desc.guidance == GUID_RDR_SEMI then
            jammable = true
        elseif desc.missileCategory == MCAT_SAM
           and desc.guidance ~= GUID_IR
           and desc.guidance ~= GUID_LASER then
            jammable = true   -- radar command-guided SAM (SA-8/15/19/22)
        end
    end
    if jammable then
        EWJam.trackedMissiles[#EWJam.trackedMissiles + 1] = {
            weapon           = w,
            shooter          = event.initiator,
            shooterTypeName  = (event.initiator and event.initiator.getTypeName)
                                and event.initiator:getTypeName() or nil,
            shooterCoalition = shooterCoalition,
            bands            = {},   -- which bands have already been rolled
        }
    end

    -- 1b) INS/GPS guided munitions (JDAM, JSOW, SLAM-ER, KAB-500S, JASSM...)
    -- The bias vector is assigned ONCE AT LAUNCH and never changes in flight.
    -- (Re-rolling every tick would make it jitter; a single fixed bias behaves
    --  like real INS drift.) Its magnitude is scaled by jamming power in the
    --  terminal phase.
    if S.gpsJamEnabled and desc and desc.guidance == GUID_INS and not isMaldWeapon(w) then
        local warhead = S.gpsDefaultWarhead
        if desc.warhead and desc.warhead.explosiveMass and desc.warhead.explosiveMass > 0 then
            warhead = desc.warhead.explosiveMass
        end
        EWJam.trackedGps[#EWJam.trackedGps + 1] = {
            weapon           = w,
            shooterCoalition = shooterCoalition,
            shooterIsPlayer  = (event.initiator and event.initiator.getPlayerName
                                and event.initiator:getPlayerName() ~= nil) or false,
            biasAngle        = math.random() * 2 * math.pi,
            biasNorm         = math.sqrt(math.random()),  -- uniform distribution within the circle
            warheadMass      = warhead,
        }
    end

    -- Log every shot's identity when debugToScreen or debugShotLog is enabled
    if S.debugToLog and (S.debugToScreen or S.debugShotLog) then
        local okd, dd = pcall(function() return w:getDesc() end)
        local okt, tt = pcall(function() return w:getTypeName() end)
        log(string.format("SHOT: %s / %s", okt and tostring(tt) or "?",
            (okd and dd and dd.displayName) and tostring(dd.displayName) or "?"))
    end

    -- 1c) MALD: track as a roving mini jammer
    if S.maldEnabled and isMaldWeapon(w) then
        EWJam.trackedMalds[#EWJam.trackedMalds + 1] = {
            weapon = w, shooterCoalition = shooterCoalition,
            born = timer.getTime(),
        }
    end

    -- 2) offensive munitions heading for SAMs (burn-through + point defence)
    if isOffensiveMunition(w) then
        EWJam.trackedHarms[#EWJam.trackedHarms + 1] = {
            weapon           = w,
            shooterCoalition = shooterCoalition,
            isAntiRadar      = forcedOffensive or (desc and desc.guidance == GUID_RDR_PASS) or false,
            pdRolled         = false,
        }
    end
end
world.addEventHandler(jamEventHandler)
EWJam.eventHandler = jamEventHandler

local function callGetPoint(obj) return obj:getPoint() end
local function callGetLife(obj)  return obj:getLife()  end

local function safeGetPoint(obj)
    if not obj then return nil end
    local ok, pt = pcall(callGetPoint, obj)
    if ok and pt and pt.x and pt.y and pt.z then return pt end
    return nil
end

local function safeGetLife(obj)
    if not obj then return 0 end
    local ok, life = pcall(callGetLife, obj)
    if ok and type(life) == "number" then return life end
    return 0
end

local lastMaldEnvelopeCheck = -99999

-- Drop dead munitions from the lists (runs with or without a jammer -> no leak)
-- checkEnvelope defaults to true so direct calls perform full culling; fastLoop
-- throttles envelope checks to S.checkInterval (5 s) to keep E-core API cost low.
local function pruneTrackedLists(checkEnvelope)
    if checkEnvelope == nil then checkEnvelope = true end

    local m = {}
    for _, e in ipairs(EWJam.trackedMissiles) do
        if alive(e.weapon) then m[#m + 1] = e end
    end
    EWJam.trackedMissiles = m

    local h = {}
    for _, e in ipairs(EWJam.trackedHarms) do
        if alive(e.weapon) then h[#h + 1] = e end
    end
    EWJam.trackedHarms = h

    local g = {}
    for _, e in ipairs(EWJam.trackedGps) do
        if alive(e.weapon) then g[#g + 1] = e end
    end
    EWJam.trackedGps = g

    local md = {}
    local nowT = timer.getTime()
    local maxAge = S.maldMaxTrackAge or 0
    local cullRad = S.maldEnvelopeCullRadius or 0
    local cullRadSq = cullRad * cullRad
    local graceAge = (S.maldEnvelopeGraceAge ~= nil) and S.maldEnvelopeGraceAge or 300
    local samPointsBySide = nil
    for _, e in ipairs(EWJam.trackedMalds) do
        if e and alive(e.weapon) then
            local age = (e.born ~= nil) and (nowT - e.born) or nil
            local tooOld = (maxAge > 0) and age and (age > maxAge)
            local outOfEnvelope = false
            if checkEnvelope and not tooOld and cullRad > 0 and age and (age > graceAge) and e.shooterCoalition ~= nil then
                local enemySide = enemyOf(e.shooterCoalition)
                if enemySide ~= nil then
                    if not samPointsBySide then samPointsBySide = {} end
                    local pts = samPointsBySide[enemySide]
                    if pts == nil then
                        pts = {}
                        local samList = EWJam.samCache[enemySide]
                        if samList and #samList > 0 then
                            for _, sd in ipairs(samList) do
                                if sd and alive(sd.unit) and safeGetLife(sd.unit) > 0 then
                                    local sp = safeGetPoint(sd.unit)
                                    if sp then pts[#pts + 1] = sp end
                                end
                            end
                        end
                        samPointsBySide[enemySide] = pts
                    end
                    if #pts > 0 then
                        local wp = safeGetPoint(e.weapon)
                        if wp then
                            local inEnvelope = false
                            for _, sp in ipairs(pts) do
                                if dist3DSq(wp, sp) <= cullRadSq then
                                    inEnvelope = true
                                    break
                                end
                            end
                            if not inEnvelope then
                                outOfEnvelope = true
                            end
                        end
                    end
                end
            end
            if not tooOld and not outOfEnvelope then
                md[#md + 1] = e
            end
        end
    end
    EWJam.trackedMalds = md
end

-- ============ GPS JAMMING (INS guided munition deviation) ============
-- Approach: we never touch the munition itself -- DCS exposes no API to steer
-- a weapon in flight. In the terminal dive we solve the BALLISTIC IMPACT
-- POINT, add the fixed bias vector, remove the weapon and detonate there. The
-- bomb lands beside the target rather than somewhere random on the map.

local function groundHeight(x, z)
    local ok, h = pcall(land.getHeight, { x = x, y = z })
    if ok and h then return h end
    return 0
end

-- Asks the guided weapon for its REAL target if it has one. Ballistic
-- prediction is useless for gliding munitions (SLAM-ER, JSOW); the target
-- point is far more accurate.
local function weaponTargetPoint(w)
    local ok, tgt = pcall(function() return w:getTarget() end)
    if ok and tgt and tgt.getPoint then
        local ok2, tp = pcall(function() return tgt:getPoint() end)
        if ok2 and tp then return tp end
    end
    return nil
end

-- Solves the ballistic impact point from current position and velocity
local function ballisticImpact(p, v)
    local h  = groundHeight(p.x, p.z)
    local dh = p.y - h
    if dh <= 0 then return { x = p.x, y = h, z = p.z } end
    local a = 4.905                                   -- 0.5 * g
    local disc = v.y * v.y + 4 * a * dh
    if disc < 0 then return { x = p.x, y = h, z = p.z } end
    local t = (v.y + math.sqrt(disc)) / (2 * a)
    if t < 0 or t > 60 then t = 0 end
    local ix, iz = p.x + v.x * t, p.z + v.z * t
    return { x = ix, y = groundHeight(ix, iz), z = iz }
end

local function runGpsJamTick()
    if not (S.gpsJamEnabled and S.enemyJammerEnabled) then return end

    for _, e in ipairs(EWJam.trackedGps) do
        local w = e.weapon
        if alive(w) and not e.resolved and e.shooterCoalition ~= nil then
            local okp, pos = pcall(function() return w:getPosition() end)
            local okv, vel = pcall(function() return w:getVelocity() end)
            if okp and okv and pos and pos.p and vel then
                local p = pos.p
                local agl = p.y - groundHeight(p.x, p.z)

                -- DECISION POINT: gpsDecisionRange short of impact, so the
                -- weapon is already off course before its terminal seeker
                -- would lock. Use the real target if it can be read, the
                -- ballistic estimate otherwise.
                -- IMPORTANT: distance is measured HORIZONTALLY. In 3D a
                -- high-released weapon would always look "far" because of its
                -- altitude and the decision would only come as it hit the
                -- ground. Horizontal range is the correct answer to "how much
                -- distance is left to the target".
                local function horizDist(a, b)
                    local dx, dz = a.x - b.x, a.z - b.z
                    return math.sqrt(dx * dx + dz * dz)
                end

                local tp = weaponTargetPoint(w)
                local impact, fire
                if tp then
                    impact = { x = tp.x, y = groundHeight(tp.x, tp.z), z = tp.z }
                    -- close enough horizontally AND below the decision altitude
                    fire   = horizDist(p, impact) <= S.gpsDecisionRange
                             and agl <= S.gpsDecisionAlt
                else
                    -- The ballistic estimate only makes sense while actually
                    -- descending. (Tomahawk/JASSM cruise low but with a small
                    -- vertical rate; this condition filters them out.)
                    if vel.y <= -S.gpsMinDescentRate then
                        impact = ballisticImpact(p, vel)
                        fire   = (horizDist(p, impact) <= S.gpsDecisionRange
                                  and agl <= S.gpsDecisionAlt)
                                 or (agl <= S.gpsTerminalAlt)
                    end
                end

                if impact and fire then
                    e.resolved = true

                    local power = gpsPowerAt(impact, e.shooterCoalition)

                    if power > 0 then
                        -- The deviation is ALWAYS between gpsMinOffset and
                        -- gpsMaxOffset. Jamming power sets the upper bound:
                        -- power 1 -> 100..200 m, power 0.5 -> 100..150 m.
                        local maxR = S.gpsMinOffset +
                            (S.gpsMaxOffset - S.gpsMinOffset) * power
                        local r  = S.gpsMinOffset + (maxR - S.gpsMinOffset) * e.biasNorm
                        local nx = impact.x + math.cos(e.biasAngle) * r
                        local nz = impact.z + math.sin(e.biasAngle) * r
                        local hit = { x = nx, y = groundHeight(nx, nz), z = nz }

                        trigger.action.explosion(hit, e.warheadMass)
                        pcall(function() w:destroy() end)

                        if e.shooterIsPlayer or S.debugToScreen then
                            debugMsg(string.format(
                                "GPS denied -- weapon deviated %.0f m (jam power %.0f%%)",
                                r, power * 100), 8)
                        else
                            log(string.format("GPS deviation: %.0f m (power %.2f)", r, power))
                        end
                    end
                end
            end
        end
    end
end

-- ============ DEFENSIVE JAMMING ============
-- The bubble is split into spoofBands bands with ONE roll per band.
-- Outer band = high chance, inner band = burn-through (low chance).
--
-- Spoof chance MULTIPLIER for a given missile:
--   1.0                -> aimed at the jammer or its own group (or unreadable)
--   escortSpoofFactor  -> aimed at ANOTHER friendly aircraft or unit
--   0                  -> not aimed at a friendly, leave it alone
-- The escort multiplier is lower because a Growler sees what is coming at
-- itself on its own RWR, and only indirectly detects what is going at
-- someone else.
local function spoofFactorFor(w, jammerUnit)
    local ok, tgt = pcall(function() return w:getTarget() end)
    if not ok or not tgt then return 1.0 end          -- target unreadable -> fall back to old behaviour

    local okn, tname = pcall(function() return tgt:getName() end)
    if okn and tname == jammerUnit:getName() then return 1.0 end

    local okg, tgrp = pcall(function() return tgt.getGroup and tgt:getGroup() end)
    if okg and tgrp and alive(tgrp) then
        local jg = jammerUnit:getGroup()
        if alive(jg) and tgrp:getName() == jg:getName() then return 1.0 end
    end

    -- another unit: is it friendly?
    local okc, tside = pcall(function() return tgt:getCoalition() end)
    if okc and tside == jammerUnit:getCoalition() then
        return S.escortSpoofFactor
    end

    return 0
end

local function runDefensiveTick()
    if #EWJam.trackedMissiles == 0 then return end
    local jammers = getJammers(timer.getTime())
    if #jammers == 0 then return end
    local defSq = S.defensiveRadius * S.defensiveRadius

    for _, e in ipairs(EWJam.trackedMissiles) do
        pcall(function()
            local w = e.weapon
            if not alive(w) then return end
            local wPos = w:getPoint()

            for _, j in ipairs(jammers) do
                local ju = j.unit
                if j.canDefensive ~= false and alive(ju) then
                    local jc = ju:getCoalition()

                    -- ONLY missiles from the opposing side. If the coalition is unknown, skip.
                    if e.shooterCoalition ~= nil and e.shooterCoalition ~= jc then
                        -- squared filter first (sqrt is expensive), then the real distance
                        local dsq = dist3DSq(ju:getPoint(), wPos)
                        local d = (dsq <= defSq) and math.sqrt(dsq) or nil

                        -- spoofMinRange: inside this it is already too late
                        -- (full burn-through), and it also keeps the explosion
                        -- off our own nose
                        local sf = (d and d >= S.spoofMinRange)
                                   and spoofFactorFor(w, ju) or 0
                        if sf > 0 then
                            local ratio = d / S.defensiveRadius   -- 1 = edge of the bubble, 0 = right on top of us
                            local band  = math.max(1, math.ceil(ratio * S.spoofBands))
                            -- band counter is PER JAMMER, so with two Growlers
                            -- each still gets its own roll
                            local key = ju:getName() .. "#" .. band

                            if not e.bands[key] then
                                e.bands[key] = true

                                local chance = S.spoofChanceClose +
                                    (S.spoofChanceFar - S.spoofChanceClose) * ratio
                                local mult = samMultiplier(e.shooterTypeName)
                                local prof = podProfile(EWJam.podByUnit[ju:getName()])
                                local sideBonus = (EWJam.packageBonusBySide and EWJam.packageBonusBySide[jc]) or 0
                                chance = chance * mult * ecmFactorFor(ju) * sf
                                          * prof.chanceMult
                                          * (S.defensivePowerMultiplier or 1.0)
                                          * (S.missileJamScale or 1.0)
                                          * (1 + sideBonus)
                                chance = math.max(0, math.min(1, chance))

                                if math.random() < chance then
                                    trigger.action.explosion(w:getPoint(), S.explosionPower)
                                    debugMsg(string.format(
                                        "Missile spoofed (%.1f nm, band %d, %.0f%% chance%s)",
                                        d / 1852, band, chance * 100,
                                        (sf < 1) and " [escort]" or ""), 6)
                                    pcall(function() w:destroy() end)
                                    return
                                end
                            end
                        end
                    end
                end
            end
        end)
    end
end

-- ============ HARM: is it aimed at this SAM? ============
-- Asks Weapon.getTarget() for the REAL target first (available on guided
-- weapons) and falls back to proximity if it cannot be read. The coalition
-- filter is mandatory either way.
local function harmDistanceToGroup(grp, samSide)
    local nearest, nearestEntry
    for _, e in ipairs(EWJam.trackedHarms) do
        local w = e.weapon
        if alive(w) and e.shooterCoalition ~= nil and e.shooterCoalition ~= samSide then
            local targetsThisGroup = nil
            local ok, tgt = pcall(function() return w:getTarget() end)
            if ok and tgt and tgt.getGroup then
                local ok2, tgrp = pcall(function() return tgt:getGroup() end)
                if ok2 and tgrp and alive(tgrp) then
                    targetsThisGroup = (tgrp:getName() == grp:getName())
                end
            end

            if targetsThisGroup ~= false then   -- target is this group OR the target is unknown
                for _, u in ipairs(grp:getUnits() or {}) do
                    if alive(u) then
                        local d = dist3D(u:getPoint(), w:getPoint())
                        if not nearest or d < nearest then
                            nearest, nearestEntry = d, e
                        end
                    end
                end
            end
        end
    end
    return nearest, nearestEntry
end

-- ============ SAM POINT DEFENCE (fast loop, ONE roll per weapon) ============
local function runPointDefenseTick()
    if not S.pointDefenseEnabled then return end
    if #EWJam.trackedHarms == 0 then return end
    local pdSq = S.harmPointDefenseRadius * S.harmPointDefenseRadius
    for _, e in ipairs(EWJam.trackedHarms) do
        local w = e.weapon
        if alive(w) and not e.pdRolled and e.shooterCoalition ~= nil then
            local defenderSide = enemyOf(e.shooterCoalition)
            local list = defenderSide and EWJam.samCache[defenderSide] or nil
            if list then
                local wPos = w:getPoint()

                -- Is the weapon REALLY going for this SAM? If the target can
                -- be read, only that group may defend itself. If not (nil),
                -- fall back to the nearest site by distance.
                local okt, tgt = pcall(function() return w:getTarget() end)
                local tgtGroupName
                if okt and tgt then
                    local okg, tg = pcall(function() return tgt.getGroup and tgt:getGroup() end)
                    if okg and tg and alive(tg) then tgtGroupName = tg:getName() end
                end

                local best, bestSq
                for _, sd in ipairs(list) do
                    if alive(sd.unit)
                       and (not tgtGroupName or sd.group:getName() == tgtGroupName) then
                        local dsq = dist3DSq(sd.unit:getPoint(), wPos)
                        if dsq <= pdSq and (not bestSq or dsq < bestSq) then
                            best, bestSq = sd, dsq
                        end
                    end
                end
                local bestDist = bestSq and math.sqrt(bestSq) or nil

                if best then
                    e.pdRolled = true   -- one decision per weapon
                    local mult = samMultiplier(best.unit:getTypeName())
                    local pd = math.min(S.harmPointDefenseMaxChance,
                        S.harmPointDefenseChanceBase / math.max(mult, 0.1))
                    if math.random() < pd then
                        trigger.action.explosion(wPos, S.explosionPower)
                        debugMsg(string.format(
                            "%s defended itself, incoming weapon destroyed (%.0f m, %.0f%% chance)",
                            best.group:getName(), bestDist, pd * 100), 6)
                        pcall(function() w:destroy() end)
                    end
                end
            end
        end
    end
end

-- ============ OFFENSIVE JAMMING (group based) ============
-- suppressedGroups is declared above jamEventHandler so S_EVENT_DEAD can prune it.

local function isSkynetDarkGroup(gName)
    return gName ~= nil
        and type(_G.SkynetDarkGroups) == "table"
        and _G.SkynetDarkGroups[gName] == true
end

local function setGroupROE(grp, hold)
    if not alive(grp) then return false end
    local ctrl = grp:getController()
    if not ctrl then return false end

    local id, val
    if grp:getCategory() == Group.Category.SHIP then
        id  = ROE_ID_NAV
        val = hold and ROE_NAV_HOLD or ROE_NAV_OPEN
    else
        id  = ROE_ID_GND
        val = hold and ROE_GND_HOLD or ROE_GND_OPEN
    end

    if type(id) ~= "number" or type(val) ~= "number" then
        log("ERROR: ROE constant unreadable, ROE not changed")
        return false
    end

    local ok, err = pcall(function() ctrl:setOption(id, val) end)
    if not ok then log("setOption error: " .. tostring(err)) end
    return ok
end

-- Collects enemy SAM GROUPS within range of the jammer (one record per group)
-- Offensive jamming range grows with altitude (radio horizon)
local function offensiveRadiusForAlt(alt)
    local r = S.offRadiusRef * math.sqrt(math.max(alt, 1) / S.offRefAlt)
    return math.max(S.offRadiusMin, math.min(S.offRadiusMax, r))
end
EWJam.offensiveRadiusForAlt = offensiveRadiusForAlt

-- Returns: whether this jammer found at least one threat (for the package count)
local function collectThreatGroups(jammerUnit, out)
    local found = false
    local side = jammerUnit:getCoalition()
    local enemySide = enemyOf(side)
    if not enemySide then return false end

    local prof = podProfile(EWJam.podByUnit[jammerUnit:getName()])
    local jp = jammerUnit:getPoint()
    local maxR = offensiveRadiusForAlt(jp.y or 0) * prof.rangeMult
    local maxRSq = maxR * maxR
    local cachedGroups = EWJam.samGroupsBySide[enemySide] or {}

    for gName, grec in pairs(cachedGroups) do
        local grp = grec.group
        if alive(grp) and not isSkynetDarkGroup(gName) then
            local nearestUnit, nearestSq, hardest
            local allShorad = true
            for _, urec in ipairs(grec.units) do
                local u = urec.unit
                if alive(u) and u:getLife() > 0 then
                    local dsq = dist3DSq(jp, u:getPoint())
                    if dsq <= maxRSq then
                        if not nearestSq or dsq < nearestSq then
                            nearestUnit, nearestSq = u, dsq
                        end
                        local m = urec.multiplier
                        if not hardest or m < hardest then hardest = m end
                        if not urec.isShorad then allShorad = false end
                    end
                end
            end

            -- LOS is only queried for the NEAREST unit (performance)
            if nearestUnit and hasLOS(jammerUnit, nearestUnit) then
                local nearestDist = math.sqrt(nearestSq)
                local ratio  = nearestDist / maxR
                local chance = S.offensiveChanceClose +
                    (S.offensiveChanceFar - S.offensiveChanceClose) * ratio

                -- MODERN SAM OFFSET: the pod closes part of the difficulty gap
                local m = hardest or 1.0
                if m < 1.0 and prof.modernComp > 0 then
                    m = m + (1.0 - m) * prof.modernComp
                end

                chance = chance * m * ecmFactorFor(jammerUnit) * prof.chanceMult
                    * (S.offensivePowerMultiplier or 1.0)
                chance = math.max(0, math.min(1, chance))

                found = true
                if not out[gName] or chance > out[gName].chance then
                    out[gName] = {
                        group        = grp,
                        side         = enemySide,
                        attackerSide = side,
                        distance     = nearestDist,
                        chance       = chance,
                        isShorad     = allShorad,
                    }
                end
            end
        end
    end
    return found
end

-- MALD COUNTER-MEASURES (band-based elimination)
-- As a MALD closes on an enemy EWGPS_ jammer it crosses the ladder's bands.
-- ONE roll per (jammer, band) pair. On a hit the MALD is removed silently; on
-- a miss it survives and keeps working at FULL strength.
local function runMaldCounterTick()
    if not (S.maldCounterEnabled and S.enemyJammerEnabled) then return end
    local ladder = S.maldCounterLadder or {}
    if #ladder == 0 then return end
    local malds = EWJam.trackedMalds
    if #malds == 0 then return end

    -- widest band (used for the saturation count and as a pre-filter)
    local maxNm = 0
    for _, entry in ipairs(ladder) do
        if entry.nm > maxNm then maxNm = entry.nm end
    end
    local maxSq = (maxNm * 1852) ^ 2

    -- pass 1: how many MALDs are inside each jammer's bubble (saturation)
    local satCount = {}
    for _, e in ipairs(malds) do
        local w = e.weapon
        if alive(w) and e.shooterCoalition ~= nil then
            local wp = w:getPoint()
            for ji, j in ipairs(EWJam.enemyJammerCache) do
                if j.side ~= e.shooterCoalition and alive(j.unit) then
                    if dist3DSq(wp, j.unit:getPoint()) <= maxSq then
                        satCount[ji] = (satCount[ji] or 0) + 1
                    end
                end
            end
        end
    end

    -- pass 2: band rolls, scaled by the saturation multiplier
    local k = S.maldCounterSaturation or 0
    for _, e in ipairs(malds) do
        local w = e.weapon
        if alive(w) and e.shooterCoalition ~= nil then
            local wp = w:getPoint()
            e.bands = e.bands or {}

            for ji, j in ipairs(EWJam.enemyJammerCache) do
                if j.side ~= e.shooterCoalition and alive(j.unit)
                   and j.unit:getLife() > 0 then
                    local jp = j.unit:getPoint()
                    if dist3DSq(wp, jp) <= maxSq then
                        local nm = dist3D(wp, jp) / 1852

                        local band, chance
                        for _, entry in ipairs(ladder) do
                            if entry.nm >= nm and (not band or entry.nm < band) then
                                band, chance = entry.nm, entry.chance
                            end
                        end

                        if band then
                            local key = j.unit:getName() .. "#" .. band
                            if not e.bands[key] then
                                e.bands[key] = true
                                local n   = satCount[ji] or 1
                                local sat = 1 / (1 + k * math.max(0, n - 1))
                                local pEff = chance * sat
                                if math.random() < pEff then
                                    debugMsg(string.format(
                                        "MALD discriminated (%d nm band, %.0f%% -- %d MALDs in range, saturation x%.2f)",
                                        band, pEff * 100, n, sat), 5)
                                    pcall(function() w:destroy() end)
                                    break
                                end
                            end
                        end
                    end
                end
            end
        end
    end
end

local function collectMaldThreats(out)
    if not S.maldEnabled then return 0 end
    if #EWJam.trackedMalds == 0 then return 0 end
    local radSq = S.maldRadius * S.maldRadius

    -- Per group, accumulate the product form:
    --   combined chance = 1 - PI(1 - p_i)
    -- Adds MALDs to the threat list, behaving like a Growler but at very short
    -- range and low individual strength. LOS is not queried: at this distance
    -- the decoy is effectively on top of the site.
    -- Returns: the number of MALDs contributing suppression.
    local perGroup = {}
    local forceBySide = { [coalition.side.BLUE] = 0, [coalition.side.RED] = 0 }

    for _, e in ipairs(EWJam.trackedMalds) do
        local w = e.weapon
        if alive(w) and e.shooterCoalition ~= nil then
            local enemySide = enemyOf(e.shooterCoalition)
            local list = enemySide and EWJam.samCache[enemySide] or nil
            if list then
                local wp = w:getPoint()
                local seen = {}
                for _, sdef in ipairs(list) do
                    if alive(sdef.unit) and sdef.unit:getLife() > 0 then
                        local gName = sdef.groupName or (alive(sdef.group) and sdef.group:getName() or nil)
                        if gName and not isSkynetDarkGroup(gName) then
                            local dsq = dist3DSq(wp, sdef.unit:getPoint())
                            if dsq <= radSq then
                                local d = math.sqrt(dsq)
                                local tn = sdef.typeName or sdef.unit:getTypeName()
                                local rec = perGroup[gName]
                                if not rec then
                                    rec = { group = sdef.group, side = enemySide,
                                            attackerSide = e.shooterCoalition,
                                            dist = d, count = 0, tn = tn }
                                    perGroup[gName] = rec
                                end
                                if d < rec.dist then
                                    rec.dist, rec.tn = d, tn
                                end
                                if not seen[gName] then
                                    seen[gName] = true
                                    rec.count = rec.count + 1
                                    forceBySide[e.shooterCoalition] = (forceBySide[e.shooterCoalition] or 0) + 1
                                end
                            end
                        end
                    end
                end
            end
        end
    end

    for gName, rec in pairs(perGroup) do
        -- Every surviving MALD is at full strength: plain independent probability
        local p = math.max(0, math.min(0.99,
            S.maldChance * samMultiplier(rec.tn) * (S.offensivePowerMultiplier or 1.0)))
        local chance = 1 - (1 - p) ^ rec.count
        chance = math.max(0, math.min(S.maldSwarmCap, chance))
        if chance > 0 and (not out[gName] or chance > out[gName].chance) then
            out[gName] = {
                group        = rec.group,
                side         = rec.side,
                attackerSide = rec.attackerSide,
                distance     = rec.dist,
                chance       = chance,
                isShorad     = isShoradType(rec.tn),
                maldOnly     = true,
            }
        end
    end

    return forceBySide
end

-- ---- PACKAGE SUPERIORITY (per coalition) ----
-- Sum as many ladder steps as the excess, then clamp at the cap.
EWJam.packageBonusBySide = {
    [coalition.side.BLUE] = 0,
    [coalition.side.RED]  = 0,
}

local function computePackageBonus(excess, anySamSite)
    if not S.packageBonusEnabled or excess <= 0 then return 0 end
    local ladder = anySamSite and S.packageLadderSam or S.packageLadderShorad
    local cap    = anySamSite and S.packageCapSam    or S.packageCapShorad
    if #ladder == 0 then return 0 end
    local b = 0
    for i = 1, excess do
        b = b + (ladder[i] or ladder[#ladder])
    end
    return math.min(cap, b)
end

local function runOffensiveTick()
    local now = timer.getTime()
    refreshSamCache(now)
    ensureJammerCache(now)
    updateAiEcm()

    local jammers = getJammers(now)
    local inRange = {}

    local growlerCountBySide = {
        [coalition.side.BLUE] = 0,
        [coalition.side.RED]  = 0,
    }
    for _, j in ipairs(jammers) do
        if j.canOffensive ~= false and alive(j.unit) then
            local jSide = j.unit:getCoalition()
            local mine = {}
            if collectThreatGroups(j.unit, mine) then
                growlerCountBySide[jSide] = (growlerCountBySide[jSide] or 0) + 1
            end

            local prof = podProfile(EWJam.podByUnit[j.unit:getName()])
            local limit = prof.maxTargets or 0

            local keys = {}
            for gName in pairs(mine) do keys[#keys + 1] = gName end
            if limit > 0 and #keys > limit then
                table.sort(keys, function(a, b)
                    local sa = (mine[a].isShorad == true)
                    local sb = (mine[b].isShorad == true)
                    if sa ~= sb then
                        return not sa
                    end
                    if mine[a].chance ~= mine[b].chance then
                        return mine[a].chance > mine[b].chance
                    end
                    return a < b
                end)
                for i = limit + 1, #keys do keys[i] = nil end
            end

            for _, gName in ipairs(keys) do
                local d = mine[gName]
                if not inRange[gName] or d.chance > inRange[gName].chance then
                    inRange[gName] = d
                end
            end
        end
    end

    -- MALDs are added AFTER the Growlers and never lower an existing chance
    local maldForceBySide = collectMaldThreats(inRange)
    if type(maldForceBySide) ~= "table" then maldForceBySide = {} end

    -- PACKAGE SUPERIORITY computed independently per attacking coalition
    for _, attSide in ipairs({ coalition.side.BLUE, coalition.side.RED }) do
        local samCount, shoradW, rawCount, anySamSite = 0, 0, 0, false
        for _, d in pairs(inRange) do
            if d.attackerSide == attSide then
                rawCount = rawCount + 1
                if d.isShorad then
                    shoradW = shoradW + S.shoradSiteWeight
                else
                    samCount = samCount + 1
                    anySamSite = true
                end
            end
        end

        local siteCount = 0
        if rawCount > 0 then
            siteCount = math.max(1,
                math.floor(samCount + math.min(shoradW, S.shoradSiteCap)))
        end

        local prevBonus = EWJam.packageBonusBySide[attSide] or 0
        local growlers = growlerCountBySide[attSide] or 0
        local malds = maldForceBySide[attSide] or 0
        local force = growlers + math.min(malds * S.maldGrowlerWeight, S.maldForceCap)
        if siteCount > 0 then
            EWJam.packageBonusBySide[attSide] = computePackageBonus(
                math.floor(force) - siteCount, anySamSite)
        else
            EWJam.packageBonusBySide[attSide] = 0
        end
        if EWJam.packageBonusBySide[attSide] ~= prevBonus then
            debugMsg(string.format("Package superiority [%s]: %.1f force / %d weighted site(s) (%d SAM + %d SHORAD, %s) -> bonus +%.0f%%",
                (attSide == coalition.side.BLUE) and "BLUE" or "RED",
                force, siteCount, samCount, rawCount - samCount,
                anySamSite and "SAM ladder" or "SHORAD ladder",
                EWJam.packageBonusBySide[attSide] * 100), 8)
        end
    end

    if S.useSkynetIntegration then
        -- Skynet Safe Mode: release any previously suppressed groups before clearing state
        local toReleaseSafe = {}
        for gName in pairs(suppressedGroups) do
            toReleaseSafe[#toReleaseSafe + 1] = gName
        end
        for _, gName in ipairs(toReleaseSafe) do
            if not isSkynetDarkGroup(gName) then
                local grp = Group.getByName(gName)
                if alive(grp) then
                    setGroupROE(grp, false)
                end
            end
            suppressedGroups[gName] = nil
            if type(_G.JammedLaunchers) == "table" then _G.JammedLaunchers[gName] = nil end
        end
        if type(_G.JammedLaunchers) == "table" then
            for gName, entry in pairs(_G.JammedLaunchers) do
                if type(entry) == "table" and entry.by == "SomonEW" and isSkynetDarkGroup(gName) then
                    _G.JammedLaunchers[gName] = nil
                end
            end
        end
        return
    end

    _G.JammedLaunchers = _G.JammedLaunchers or {}
    local untilT = now + (S.checkInterval or 5) + 2
    for gName, d in pairs(inRange) do
        local chance = d.chance

        -- HARM BURN-THROUGH: a HARM closing on this group weakens suppression
        local harmDist = harmDistanceToGroup(d.group, d.side)
        if harmDist and harmDist <= S.harmBurnThroughRadius then
            local hr = harmDist / S.harmBurnThroughRadius
            local hm = S.harmSuppressionBreakMultiplier +
                (1 - S.harmSuppressionBreakMultiplier) * hr
            chance = math.max(0, math.min(1, chance * hm))
        end

        local sideBonus = (d.attackerSide and EWJam.packageBonusBySide[d.attackerSide]) or 0
        chance = chance * (1 + sideBonus)
        -- Decoy-only suppression cannot exceed maldSwarmCap: a swarm can
        -- saturate a site but never silence it completely on its own.
        if d.maldOnly then chance = math.min(chance, S.maldSwarmCap) end
        chance = math.max(0, math.min(1, chance))

        if math.random() < chance then
            if not suppressedGroups[gName] then
                if setGroupROE(d.group, true) then
                    suppressedGroups[gName] = true
                    _G.JammedLaunchers[gName] = { untilT = untilT, by = "SomonEW" }
                    debugMsg(string.format("%s (%.1f nm) jammed -> WEAPON HOLD (%.0f%%)",
                        gName, d.distance / 1852, chance * 100), 5)
                end
            else
                -- Refresh handshake lease while suppression remains active
                _G.JammedLaunchers[gName] = { untilT = untilT, by = "SomonEW" }
            end
        else
            if suppressedGroups[gName] then
                if setGroupROE(d.group, false) then
                    suppressedGroups[gName] = nil
                    _G.JammedLaunchers[gName] = nil
                    debugMsg(string.format("%s (%.1f nm) jam broken -> OPEN FIRE (%.0f%% failed)",
                        gName, d.distance / 1852, chance * 100), 5)
                end
            end
        end
    end

    -- RELEASE groups that fell out of range, went dark in Skynet, or lost their jammer
    local toRelease = {}
    for gName in pairs(suppressedGroups) do
        if not inRange[gName] then toRelease[#toRelease + 1] = gName end
    end
    for _, gName in ipairs(toRelease) do
        if isSkynetDarkGroup(gName) then
            -- Do NOT write OPEN_FIRE while Skynet has the site dark (e.g. HARM shutdown or
            -- mobile relocation WEAPON_HOLD). Clearing _G.JammedLaunchers[gName] lets Skynet's
            -- goLive() / evaluateMobilePhase() restore OPEN_FIRE cleanly on wake-up with zero deadlock.
            debugMsg(gName .. " dark in Skynet -> jam lease cleared", 5)
        else
            local grp = Group.getByName(gName)
            if alive(grp) then
                setGroupROE(grp, false)
                debugMsg(gName .. " out of jamming -> OPEN FIRE", 5)
            end
        end
        suppressedGroups[gName] = nil
        if type(_G.JammedLaunchers) == "table" then _G.JammedLaunchers[gName] = nil end
    end

    -- Sweep any stale SomonEW lease entries for groups that Skynet turned dark
    -- (e.g. across a mid-mission script reload where local suppressedGroups was reset).
    if type(_G.JammedLaunchers) == "table" then
        for gName, entry in pairs(_G.JammedLaunchers) do
            if type(entry) == "table" and entry.by == "SomonEW" and isSkynetDarkGroup(gName) then
                _G.JammedLaunchers[gName] = nil
            end
        end
    end
end
EWJam.getJammers = getJammers
EWJam.runOffensiveTick = runOffensiveTick
EWJam.runDefensiveTick = runDefensiveTick
EWJam.collectThreatGroups = collectThreatGroups
EWJam.isSkynetDarkGroup = isSkynetDarkGroup
EWJam.suppressedGroups = suppressedGroups
EWJam.isOffensiveMunition = isOffensiveMunition
EWJam.isForcedOffensiveMunition = isForcedOffensiveMunition
EWJam.isMaldWeapon = isMaldWeapon
EWJam.pruneTrackedLists = pruneTrackedLists
EWJam.eventHandler = jamEventHandler

-- ============ LOOPS (never stop, even on error) ============
local function offensiveLoop(_, t)
    local ok, err = pcall(runOffensiveTick)
    if not ok then env.error("[SomonEW] offensive tick error: " .. tostring(err), false) end
    return t + S.checkInterval
end

local function fastLoop(_, t)
    local ok, err = pcall(function()
        local nowT = t or timer.getTime()
        ensureJammerCache(nowT)
        local envelopeInterval = S.checkInterval or 5
        local doEnvelope = (nowT - lastMaldEnvelopeCheck) >= envelopeInterval
        if doEnvelope then lastMaldEnvelopeCheck = nowT end
        pruneTrackedLists(doEnvelope)
        runMaldCounterTick()
        runGpsJamTick()
        runPointDefenseTick()
        runDefensiveTick()
    end)
    if not ok then env.error("[SomonEW] fast tick error: " .. tostring(err), false) end
    return t + S.fastInterval
end

local function notifyLoop(_, t)
    local ok, err = pcall(function() runPlayerNotifyTick(t) end)
    if not ok then env.error("[SomonEW] notify tick error: " .. tostring(err), false) end
    return t + S.ecmNotifyInterval
end

timer.scheduleFunction(offensiveLoop, nil, timer.getTime() + 2)
timer.scheduleFunction(fastLoop,      nil, timer.getTime() + 2)
timer.scheduleFunction(notifyLoop,    nil, timer.getTime() + 3)
timer.scheduleFunction(function() pcall(jammerStartupReport) end, nil, timer.getTime() + 5)

debugMsg("v" .. EWJam.version .. " loaded. Automatic jammer detection active" ..
    (S.useSkynetIntegration and " (Skynet mode: ROE untouched)." or "."), 10)
