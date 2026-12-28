env.info("--- SKYNET VERSION: Luci1241-3.2.1-retribution | BUILD TIME: 27.12.2026 2354Z ---")
do
--this file contains the required units per sam type
samTypesDB = {	
	['S-200'] = {
        ['type'] = 'complex',
        ['searchRadar'] = {
            ['RLS_19J6'] = {
                ['name'] = {
                    ['NATO'] = 'Tin Shield',
                },
			},
			['p-19 s-125 sr'] = {
				['name'] = {
					['NATO'] = 'Flat Face',
				},
			},
			['P14_SR'] = {
				['name'] = {
					['NATO'] = 'Tall King',
				},
			},
			['EWR P-37 BAR LOCK'] = {
				['name'] = {
					['NATO'] = 'Bar Lock',
				},
				['fallback_range'] = 350000,
			},
		},
        ['trackingRadar'] = {
            ['RPC_5N62V'] = {
            },
        },
        ['launchers'] = {
            ['S-200_Launcher'] = {
            },
        },
        ['name'] = {
            ['NATO'] = 'SA-5 Gammon',
        },
        ['harm_detection_chance'] = 60
    },
	['S-300'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['S-300PS 40B6MD sr'] = {
				['name'] = {
					['NATO'] = 'Clam Shell',
				},
			},
			['S-300PS 64H6E sr'] = {
				['name'] = {
					['NATO'] = 'Big Bird',
				},
				['fallback_range'] = 160000,
			},
			['S-300PS 40B6MD sr_19J6'] = {
				['name'] = {
					['NATO'] = 'Tin Shield',
				},
			}
		},
		['trackingRadar'] = {
			['S-300PS 40B6M tr'] = {
			},	
			['S-300PS 5H63C 30H6_tr'] = {
			},
		},
		['launchers'] = {
			['S-300PS 5P85D ln'] = {
			},
			['S-300PS 5P85C ln'] = {
			},
		},
		['misc'] = {
			['S-300PS 54K6 cp'] = {
				['required'] = true,
			},
		},
		['name'] = {
			['NATO'] = 'SA-10 Grumble',
		},
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true
	},
	['Buk'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['SA-11 Buk SR 9S18M1'] = {
				['name'] = {
					['NATO'] = 'Snow Drift',
				},
			},
		},
		['launchers'] = {
			['SA-11 Buk LN 9A310M1'] = {
			},
		},
		['misc'] = {
			['SA-11 Buk CC 9S470M1'] = {
				['required'] = true,
			},
		},
		['name'] = {
			['NATO'] = 'SA-11 Gadfly',
		},
		['harm_detection_chance'] = 70
	},
	['S-125'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['p-19 s-125 sr'] = {
				['name'] = {
					['NATO'] = 'Flat Face',
				},
			},	
		},
		['trackingRadar'] = {
			['snr s-125 tr'] = {
			},
		},
		['launchers'] = {
			['5p73 s-125 ln'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-3 Goa',
		},
		['harm_detection_chance'] = 30
	},
    ['S-75'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['p-19 s-125 sr'] = {
				['name'] = {
					['NATO'] = 'Flat Face',
				},
			},
		},
		['trackingRadar'] = {
			['SNR_75V'] = {
			},
		},
		['launchers'] = {
			['S_75M_Volhov'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-2 Guideline',
		},
		['harm_detection_chance'] = 30
	},
	['Kub'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['Kub 1S91 str'] = {
				['name'] = {
					['NATO'] = 'Straight Flush',
				},
			},
		},
		['launchers'] = {
			['Kub 2P25 ln'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-6 Gainful',
		},
		['harm_detection_chance'] = 40
	},
	['Patriot'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['Patriot str'] = {
				['name'] = {
					['NATO'] = 'Patriot str',
				},
			},
		},
		['launchers'] = {
			['Patriot ln'] = {
			},
		},
		['misc'] = {
			['Patriot cp'] = {
				['required'] = false,
			},
			['Patriot EPP']  = {
				['required'] = false,
			},
			['Patriot ECS']  = {
				['required'] = true,
			},
			['Patriot AMG']  = {
				['required'] = false,
			},
		},
		['name'] = {
			['NATO'] = 'Patriot',
		},
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true
	},
	['Hawk'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['Hawk sr'] = {
				['name'] = {
					['NATO'] = 'Hawk str',
				},
			},
		},
		['trackingRadar'] = {
			['Hawk tr'] = {
			},
		},
		['launchers'] = {
			['Hawk ln'] = {
			},
		},

		['name'] = {
			['NATO'] = 'Hawk',
		},
		['harm_detection_chance'] = 40

	},	
	['Roland ADS'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['Roland Radar'] = {
				['name'] = {
					['NATO'] = 'Roland EWR',
				},
			},
		},
		['launchers'] = {
			['Roland ADS'] = {
			},
		},
		['name'] = {
			['NATO'] = 'Roland ADS',
		},
		['harm_detection_chance'] = 60
	},	
	['NASAMS'] = {
		['type'] = 'complex',
		['searchRadar'] = {
			['NASAMS_Radar_MPQ64F1'] = {
			},
		},
		['launchers'] = {
			['NASAMS_LN_B'] = {		
			},
			['NASAMS_LN_C'] = {		
			},
		},
		
		['name'] = {
			['NATO'] = 'NASAMS',
		},
		['misc'] = {
			['NASAMS_Command_Post'] = {
				['required'] = false,
			},
		},
		['can_engage_harm'] = true,
		['harm_detection_chance'] = 90,
		['arm_capacity'] = 2
	},	
	['2S6 Tunguska'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['2S6 Tunguska'] = {
			},
		},
		['launchers'] = {
			['2S6 Tunguska'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-19 Grison',
		},
		['fire_on_march'] = true
	},		
	['Osa'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['Osa 9A33 ln'] = {
			},
		},
		['launchers'] = {
			['Osa 9A33 ln'] = {
			
			},
		},
		['name'] = {
			['NATO'] = 'SA-8 Gecko',
		},
		['harm_detection_chance'] = 20
	},	
	['Strela-10M3'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['Strela-10M3'] = {
				['trackingRadar'] = true,
			},
		},
		['launchers'] = {
			['Strela-10M3'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-13 Gopher',
		},
	},	
	['Strela-1 9P31'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['Strela-1 9P31'] = {
			},
		},
		['launchers'] = {
			['Strela-1 9P31'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-9 Gaskin',
		},
		['harm_detection_chance'] = 20
	},
	['Tor'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['Tor 9A331'] = {
			},
		},
		['launchers'] = {
			['Tor 9A331'] = {
			},
		},
		['name'] = {
			['NATO'] = 'SA-15 Gauntlet',
		},
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true,
		['fire_on_march'] = true,
		['arm_capacity'] = 2
		
	},
	['Gepard'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['Gepard'] = {
			},
		},
		['launchers'] = {
			['Gepard'] = {
			},
		},
		['name'] = {
			['NATO'] = 'Gepard',
		},
		['harm_detection_chance'] = 10
	},		
    ['Rapier'] = {
        ['searchRadar'] = {
            ['rapier_fsa_blindfire_radar'] = {
            },
        },
        ['launchers'] = {
        	['rapier_fsa_launcher'] = {
				['trackingRadar'] = true,
			},
        },
        ['misc'] = {
            ['rapier_fsa_optical_tracker_unit'] = {
                ['required'] = true,
            },
        },
        ['name'] = {
			['NATO'] = 'Rapier',
		},
		['harm_detection_chance'] = 10
    },	
	['ZSU-23-4 Shilka'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['ZSU-23-4 Shilka'] = {
			},
		},
		['launchers'] = {
			['ZSU-23-4 Shilka'] = {
			},
		},
		['name'] = {
			['NATO'] = 'Zues',
		},
		['harm_detection_chance'] = 10
	},
	['HQ-7'] = {
		['searchRadar'] = {
			['HQ-7_STR_SP'] = {
				['name'] = {
					['NATO'] = 'CSA-4',
				},
			},
		},
		['launchers'] = {
			['HQ-7_LN_SP'] = {
			},
		},
		['name'] = {
			['NATO'] = 'CSA-4',
		},
		['harm_detection_chance'] = 30
	},	
	['Phalanx'] = {
		['type'] = 'single',
		['searchRadar'] = {
			['HEMTT_C-RAM_Phalanx'] = {
				['fallback_range'] = 10000,
			},
		},
		['launchers'] = {
			['HEMTT_C-RAM_Phalanx'] = {
				['shell_range'] = 2000,
			},
		},
		['name'] = {
			['NATO'] = 'Phalanx',
		},
		['harm_detection_chance'] = 40,
		['can_engage_harm'] = true,
		['arm_capacity'] = 2
	},	
	['CHAP_Tor-M2'] = {
		['type'] = 'single',
		['searchRadar'] = { ['CHAP_TorM2'] = {} },
		['launchers'] = { ['CHAP_TorM2'] = {} },
		['name'] = { ['NATO'] = 'SA-15 Gauntlet' },
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true,
		['fire_on_march'] = true,
		['arm_capacity'] = 4
	},
	['CHAP_Pantsir-S1'] = {
		['type'] = 'single',
		['searchRadar'] = { ['CHAP_PantsirS1'] = {} },
		['launchers'] = { ['CHAP_PantsirS1'] = {} },
		['name'] = { ['NATO'] = 'SA-22 Greyhound' },
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true,
		['fire_on_march'] = true,
		['arm_capacity'] = 4
	},
	['CHAP_IRIS-T_SLM'] = {
		['type'] = 'complex',
		['searchRadar'] = { ['CHAP_IRISTSLM_STR'] = { ['name'] = { ['NATO'] = 'IRIS-T SLM TRML-4D' }, ['fallback_range'] = 250000 } },
		['launchers'] = { ['CHAP_IRISTSLM_LN'] = {} },
		['misc'] = { ['CHAP_IRISTSLM_CP'] = { ['required'] = true } },
		['name'] = { ['NATO'] = 'IRIS-T SLM' },
		['harm_detection_chance'] = 95,
		['can_engage_harm'] = true,
		['arm_capacity'] = 2
	},
	['CHAP_PGZ-09'] = {
		['type'] = 'single',
		['searchRadar'] = { ['CHAP_PGZ09'] = {} },
		['launchers'] = { ['CHAP_PGZ09'] = { ['shell_range'] = 4000 } },
		['name'] = { ['NATO'] = 'PGZ-09' },
		['harm_detection_chance'] = 30,
		['fire_on_march'] = true
	},
	['SON-9'] = {
		['type'] = 'complex',
		['searchRadar'] = { ['SON_9'] = { ['name'] = { ['NATO'] = 'Fire Can' }, ['fallback_range'] = 55000 } },
		['launchers'] = { ['KS-19'] = { ['shell_range'] = 20000 }, ['S-60_Type59_Artillery'] = { ['shell_range'] = 5000 } },
		['name'] = { ['NATO'] = 'Fire Can' },
		['harm_detection_chance'] = 15
	},
	['Chaparral'] = {
		['type'] = 'single',
		['searchRadar'] = { ['M48 Chaparral'] = { ['trackingRadar'] = true } },
		['launchers'] = { ['M48 Chaparral'] = {} },
		['name'] = { ['NATO'] = 'Chaparral' },
		['harm_detection_chance'] = 10
	},
	['Linebacker'] = {
		['type'] = 'single',
		['searchRadar'] = { ['M6 Linebacker'] = {} },
		['launchers'] = { ['M6 Linebacker'] = {} },
		['name'] = { ['NATO'] = 'Linebacker' },
		['harm_detection_chance'] = 20
	},
	['Vulcan'] = {
		['type'] = 'single',
		['searchRadar'] = { ['M163 Vulcan'] = {} },
		['launchers'] = { ['M163 Vulcan'] = {} },
		['name'] = { ['NATO'] = 'Vulcan' },
		['harm_detection_chance'] = 10
	},
	['Avenger'] = {
		['type'] = 'single',
		['searchRadar'] = { ['M1097 Avenger'] = { ['trackingRadar'] = true } },
		['launchers'] = { ['M1097 Avenger'] = {} },
		['name'] = { ['NATO'] = 'Avenger' },
		['harm_detection_chance'] = 10
	},
-- Start of RED EW radars:
	['P-14 EWR'] = {
		['type'] = 'ewr',
		['searchRadar'] = { ['P14_SR'] = { ['name'] = { ['NATO'] = 'Tall King' } } },
		['harm_detection_chance'] = 60
	},
	['Roland EWR'] = {
		['type'] = 'ewr',
		['searchRadar'] = { ['Roland Radar'] = { ['name'] = { ['NATO'] = 'Roland EWR' } } },
		['harm_detection_chance'] = 60
	},	
	['1L13 EWR'] = {
		['type'] = 'ewr',
		['searchRadar'] = {
			['1L13 EWR'] = {
				['name'] = {
					['NATO'] = 'Box Spring',
				},
			},
		},
		['harm_detection_chance'] = 60
	},
	['55G6 EWR'] = {
		['type'] = 'ewr',
		['searchRadar'] = {
			['55G6 EWR'] = {
				['name'] = {
					['NATO'] = 'Tall Rack',
				},
			},
		},
		['harm_detection_chance'] = 60
	},
	['Dog Ear'] = {
		['type'] = 'ewr',
		['searchRadar'] = {
			['Dog Ear radar'] = {
				['name'] = {
					['NATO'] = 'Dog Ear',
				},
			},
		},
		['harm_detection_chance'] = 20
	},
-- Start of BLUE EW radars:
	['FPS-117 Dome'] = {
		['type'] = 'ewr',
		['searchRadar'] = {
			['FPS-117 Dome'] = {
				['name'] = {
					['NATO'] = 'FPS-117 Dome',
				},
			},
		},
		['harm_detection_chance'] = 80
	},
	['FPS-117'] = {
		['type'] = 'ewr',
		['searchRadar'] = {
			['FPS-117'] = {
				['name'] = {
					['NATO'] = 'FPS-117',
				},
			},
		},
		['harm_detection_chance'] = 80
	}
}
end
do
-- this file contains the definitions for the HightDigitSAMSs: https://github.com/Auranis/HighDigitSAMs

--EW radars used in multiple SAM systems:

s300PMU164N6Esr = {
	['name'] = {
		['NATO'] = 'Big Bird',
	},
}

s300PMU140B6MDsr = {
	['name'] = {
		['NATO'] = 'Clam Shell',
	},
}

--[[ units in SA-10 group Gargoyle:
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 54K6 cp
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 5P85CE ln
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 5P85DE ln
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 40B6MD sr
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 64N6E sr
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 40B6M tr
2020-12-10 18:27:27.050 INFO    SCRIPTING: S-300PMU1 30N6E tr
--]]
samTypesDB['S-300PMU1'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300PMU1 40B6MD sr'] = s300PMU140B6MDsr,
		['S-300PMU1 64N6E sr'] = s300PMU164N6Esr,
		
		['S-300PS 40B6MD sr'] = {
			['name'] = {
				['NATO'] = 'Clam Shell',
			},
		},
		['S-300PS 64H6E sr'] = {
			['name'] = {
				['NATO'] = 'Big Bird',
			},
			['fallback_range'] = 160000,
		},
	},
	['trackingRadar'] = {
		['S-300PMU1 40B6M tr'] = {
			['name'] = {
				['NATO'] = 'Grave Stone',
			},
		},
		['S-300PMU1 30N6E tr'] = {
			['name'] = {
				['NATO'] = 'Flap Lid',
			},

		},
		['S-300PS 40B6M tr'] = {
			['name'] = {
				['NATO'] = '',
			},
		},
	},
	['misc'] = {
		['S-300PMU1 54K6 cp'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['S-300PMU1 5P85CE ln'] = {
		},
		['S-300PMU1 5P85DE ln'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-20A Gargoyle'
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}	

--[[ Units in the SA-23 Group:
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9A82ME ln
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9A83ME ln
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9S15M2 sr
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9S19M2 sr
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9S32ME tr
2020-12-11 16:40:52.072 INFO    SCRIPTING: S-300VM 9S457ME cp

]]--
samTypesDB['S-300VM'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300VM 9S15M2 sr'] = {
			['name'] = {
				['NATO'] = 'Bill Board-C',
			},
		},
		['S-300VM 9S19M2 sr'] = {
			['name'] = {
				['NATO'] = 'High Screen-B',
			},
		},
	},
	['trackingRadar'] = {
		['S-300VM 9S32ME tr'] = {
		},
	},
	['misc'] = {
		['S-300VM 9S457ME cp'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['S-300VM 9A82ME ln'] = {
		},
		['S-300VM 9A83ME ln'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-23 Antey-2500'
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}	

--[[ Units in the SA-10B Group:
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS SA-10B 40B6MD MAST sr
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS SA-10B 54K6 cp
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS 5P85SE_mod ln
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS 5P85SU_mod ln
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS 64H6E TRAILER sr
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS 30N6 TRAILER tr
2021-01-01 20:39:14.413 INFO    SCRIPTING: S-300PS SA-10B 40B6M MAST tr
--]]
samTypesDB['S-300PS'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300PS SA-10B 40B6MD MAST sr'] = {
			['name'] = {
				['NATO'] = 'Clam Shell',
			},
		},
		['S-300PS SA-10B 76N6E sr'] = {
			['name'] = {
				['NATO'] = 'Clam Shell',
			},
		},
		['S-300PS 64H6E TRAILER sr'] = {
		},
		['S-300PS 64H6E MOD sr'] = {
			['name'] = {
				['NATO'] = 'Big Bird',
			},
		},
	},
	['trackingRadar'] = {
		['S-300PS 30N6 TRAILER tr'] = {
		},
		['S-300PS SA-10B 40B6M MAST tr'] = {
		},
		['S-300PS SA-10B 30N6 MAST tr'] = {
		},
		['S-300PS 40B6M tr'] = {
		},
		['S-300PMU1 40B6M tr'] = {
		},	
		['S-300PMU1 30N6E tr'] = {
		},		
	},
	['misc'] = {
		['S-300PS SA-10B 54K6 cp'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['S-300PS 5P85SE_mod ln'] = {
		},
		['S-300PS 5P85SU_mod ln'] = {
		},
		['S-300PS 5P85_1_mod ln'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-10B Grumble'
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

--[[ Extra launchers for the in game SA-10C and HighDigitSAMs SA-10B, SA-20B
2021-01-01 21:04:19.908 INFO    SCRIPTING: S-300PS 5P85DE ln
2021-01-01 21:04:19.908 INFO    SCRIPTING: S-300PS 5P85CE ln
--]]

local s300launchers = samTypesDB['S-300']['launchers']
s300launchers['S-300PS 5P85DE ln'] = {}
s300launchers['S-300PS 5P85CE ln'] = {}

local s300launchers = samTypesDB['S-300PS']['launchers']
s300launchers['S-300PS 5P85DE ln'] = {}
s300launchers['S-300PS 5P85CE ln'] = {}

local s300launchers = samTypesDB['S-300PMU1']['launchers']
s300launchers['S-300PS 5P85DE ln'] = {}
s300launchers['S-300PS 5P85CE ln'] = {}

--[[
New launcher for the SA-11 complex, will identify as SA-17
SA-17 Buk M1-2 LN 9A310M1-2
 --]]
samTypesDB['Buk-M2'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['SA-11 Buk SR 9S18M1'] = {
			['name'] = {
				['NATO'] = 'Snow Drift',
			},
		},
	},
	['launchers'] = {
		['SA-17 Buk M1-2 LN 9A310M1-2'] = {
		},
	},
	['misc'] = {
		['SA-11 Buk CC 9S470M1'] = {
			['required'] = true,
		},
	},
	['name'] = {
		['NATO'] = 'SA-17 Grizzly',
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

--[[
New launcher for the SA-2 complex: S_75M_Volhov_V759
--]]
local s75launchers = samTypesDB['S-75']['launchers']
s75launchers['S_75M_Volhov_V759'] = {}

--[[
New launcher for the SA-3 complex:
--]]
local s125launchers = samTypesDB['S-125']['launchers']
s125launchers['5p73 V-601P ln'] = {}

--[[
New launcher for the SA-2 complex: HQ_2_Guideline_LN
--]]
local s125launchers = samTypesDB['S-75']['launchers']
s125launchers['HQ_2_Guideline_LN'] = {}

--[[
SA-12 Gladiator / Giant:
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9S15 sr
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9S19 sr
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9S32 tr
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9S457 cp
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9A83 ln
2021-03-19 21:24:22.620 INFO    SCRIPTING: S-300V 9A82 ln
--]]
samTypesDB['S-300V'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300V 9S15 sr'] = {
			['name'] = {
				['NATO'] = 'Bill Board',
			},
		},
		['S-300V 9S19 sr'] = {
			['name'] = {
				['NATO'] = 'High Screen',
			},
		},
	},
	['trackingRadar'] = {
		['S-300V 9S32 tr'] = {
			['name'] = { ['NATO'] = 'Grill Pan' },
			},
	},
	['misc'] = {
		['S-300V 9S457 cp'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['S-300V 9A83 ln'] = {
		},
		['S-300V 9A82 ln'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-12 Gladiator/Giant'
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

--[[
SA-20B Gargoyle B:

2021-03-25 19:15:02.135 INFO    SCRIPTING: S-300PMU2 64H6E2 sr
2021-03-25 19:15:02.135 INFO    SCRIPTING: S-300PMU2 92H6E tr
2021-03-25 19:15:02.135 INFO    SCRIPTING: S-300PMU2 5P85SE2 ln
2021-03-25 19:15:02.135 INFO    SCRIPTING: S-300PMU2 54K6E2 cp
--]]

samTypesDB['S-300PMU2'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300PMU2 64H6E2 sr'] = {
			['name'] = {
				['NATO'] = '',
			},
		},
		['S-300PMU1 40B6MD sr'] = s300PMU140B6MDsr,
		['S-300PMU1 64N6E sr'] = s300PMU164N6Esr,
	},
	['trackingRadar'] = {
		['S-300PMU2 92H6E tr'] = {
		},
		['S-300PMU2 40B6M tr'] = {
		},
		['S-300PS 40B6M tr'] = {
		},
		['S-300PMU1 40B6M tr'] = {
		},
		['S-300PMU1 30N6E tr'] = {
		},
	},
	['misc'] = {
		['S-300PMU2 54K6E2 cp'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['S-300PMU2 5P85SE2 ln'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-20B Gargoyle B'
	},
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

--[[

--]]
end

-- HighDigitSAMs Ultimate Compilation (PR #956 + PR #117 EWRs + SAMPT_MLT_Blk2 fix)
samTypesDB['S-400'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-400 91N6E sr'] = { ['name'] = { ['NATO'] = 'Big Bird' } },
		['S-400 96L6E sr'] = { ['name'] = { ['NATO'] = 'Cheese Board' } },
		['S-400 96L6E mast sr'] = { ['name'] = { ['NATO'] = 'Cheese Board' } },
	},
	['trackingRadar'] = {
		['S-400 92N6E tr'] = { ['name'] = { ['NATO'] = 'Grave Stone' } },
		['S-400 92N6E mast tr'] = { ['name'] = { ['NATO'] = 'Grave Stone' } },
	},
	['misc'] = {
		['S-400 55K6 cp'] = { ['required'] = true },
	},
	['launchers'] = {
		['S-400 51P6A ln'] = {},
		['S-400 51P6A (9M96E2) ln'] = {},
		['S-400 51P6A (40N6E) ln'] = {},
	},
	['name'] = { ['NATO'] = 'SA-21 Growler' },
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

samTypesDB['S-300V4'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['S-300V4 9S15MDE sr'] = { ['name'] = { ['NATO'] = 'Bill Board-M' } },
		['S-300V4 9S19M-1E sr'] = { ['name'] = { ['NATO'] = 'High Screen-M' } },
	},
	['trackingRadar'] = {
		['S-300V4 9S32M-1E tr'] = { ['name'] = { ['NATO'] = 'Grill Pan-M' } },
	},
	['misc'] = {
		['S-300V4 9S457-2E cp'] = { ['required'] = true },
	},
	['launchers'] = {
		['S-300V4 9A82M-2E ln'] = {},
		['S-300V4 9A83M-2E ln'] = {},
		['S-300V4 9A84M-2E ln'] = {},
	},
	['name'] = { ['NATO'] = 'SA-23 Antey-4000' },
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

samTypesDB['SAMP/T'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['SAMPT_MRI_ARABEL'] = { ['name'] = { ['NATO'] = 'Arabel' } },
		['SAMPT_MRI_GF300'] = { ['name'] = { ['NATO'] = 'Ground Fire 300' } },
	},
	['trackingRadar'] = {
		['SAMPT_MRI_ARABEL'] = {},
		['SAMPT_MRI_GF300'] = {},
	},
	['misc'] = {
		['SAMPT_MC'] = { ['required'] = true },
	},
	['launchers'] = {
		['SAMPT_MLT'] = {},
		['SAMPT_MLT_Blk1'] = {},
		['SAMPT_MLT_Blk1NT'] = {},
		['SAMPT_MLT_Blk2'] = {},
	},
	['name'] = { ['NATO'] = 'SAMP/T' },
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true
}

samTypesDB['Pantsir-SM'] = {
	['type'] = 'single',
	['searchRadar'] = { ['Pantsir_SM'] = {} },
	['launchers'] = { ['Pantsir_SM'] = {} },
	['name'] = { ['NATO'] = 'SA-22 Greyhound' },
	['harm_detection_chance'] = 90,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
}

samTypesDB['S-75']['trackingRadar']['ERO_SA2_SNR75'] = {}

samTypesDB['EWR 1L119 Nebo-SVU'] = {
	['type'] = 'ewr',
	['searchRadar'] = { ['EWR 1L119 Nebo-SVU'] = { ['name'] = { ['NATO'] = 'Nebo-SVU' }, ['fallback_range'] = 400000 } },
	['harm_detection_chance'] = 85
}

samTypesDB['EWR 55G6U NEBO-U'] = {
	['type'] = 'ewr',
	['searchRadar'] = { ['EWR 55G6U NEBO-U'] = { ['name'] = { ['NATO'] = 'Tall Rack' }, ['fallback_range'] = 500000 } },
	['harm_detection_chance'] = 85
}

samTypesDB['EWR P-37 BAR LOCK'] = {
	['type'] = 'ewr',
	['searchRadar'] = { ['EWR P-37 BAR LOCK'] = { ['name'] = { ['NATO'] = 'Bar Lock' }, ['fallback_range'] = 350000 } },
	['harm_detection_chance'] = 60
}

samTypesDB['EWR Generic radar tower'] = {
	['type'] = 'ewr',
	['searchRadar'] = { ['EWR Generic radar tower'] = { ['name'] = { ['NATO'] = 'Generic EWR' }, ['fallback_range'] = 350000 } },
	['harm_detection_chance'] = 70
}

-- HighDigitSAMs / IDF Mods Israel Air Defense (Iron Dome, David's Sling, EL/M-2084 MMR)
do
	local elm2084SearchRadars = {
		['ELM2084_MMR_AD_RT'] = { ['name'] = { ['NATO'] = 'ELM-2084 MMR' }, ['fallback_range'] = 475000 },
		['ELM2084_MMR_AD_SC'] = { ['name'] = { ['NATO'] = 'ELM-2084 MMR' }, ['fallback_range'] = 650000 },
		['ELM2084_MMR_WLR'] = { ['name'] = { ['NATO'] = 'ELM-2084 MMR' }, ['fallback_range'] = 160000 },
	}

	samTypesDB['Iron_Dome'] = {
		['type'] = 'complex',
		['searchRadar'] = elm2084SearchRadars,
		['misc'] = {
			['Iron_Dome_David_Sling_CP'] = { ['required'] = true },
		},
		['launchers'] = {
			['IRON_DOME_LN'] = {},
		},
		['name'] = { ['NATO'] = 'Iron Dome' },
		['harm_detection_chance'] = 90,
		['can_engage_harm'] = true,
		['arm_capacity'] = 4
	}

	samTypesDB['Davids_Sling'] = {
		['type'] = 'complex',
		['searchRadar'] = elm2084SearchRadars,
		['misc'] = {
			['Iron_Dome_David_Sling_CP'] = { ['required'] = true },
		},
		['launchers'] = {
			['DAVID_SLING_LN'] = {},
		},
		['name'] = { ['NATO'] = "David's Sling" },
		['harm_detection_chance'] = 95,
		['can_engage_harm'] = true,
		['arm_capacity'] = 2
	}

	samTypesDB['ELM2084_EWR'] = {
		['type'] = 'ewr',
		['searchRadar'] = elm2084SearchRadars,
		['harm_detection_chance'] = 90
	}
end

do
-- this file contains the definitions for the CurrentHill Chinese Military Asset Pack: https://www.currenthill.com/china

samTypesDB['PGL-625'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['PGL_625'] = {
		},
	},
	['launchers'] = {
		['PGL_625'] = {
			['shell_range'] = 3000,
		},
	},
	['name'] = {
		['NATO'] = 'PGL=625 SPAAGM',
	},
	['harm_detection_chance'] = 24,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['HQ-17A'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['HQ17A'] = {
		},
	},
	['launchers'] = {
		['HQ17A'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-22 Greyhound',
	},
	['harm_detection_chance'] = 56,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['PGZ-09'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_PGZ09'] = {
		},
	},
	['launchers'] = {
		['CH_PGZ09'] = {
			['shell_range'] = 4000,
		},
	},
	['name'] = {
		['NATO'] = 'PGZ-09',
	},
	['harm_detection_chance'] = 14,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}


samTypesDB['PGZ-95'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_PGZ95'] = {
		},
	},
	['launchers'] = {
		['CH_PGZ95'] = {
			['shell_range'] = 2500,
		},
	},
	['name'] = {
		['NATO'] = 'PGZ-95',
	},
	['harm_detection_chance'] = 16,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['LD-3000'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_LD3000'] = {
			['fallback_range'] = 15000,
		},
	},
	['launchers'] = {
		['CH_LD3000'] = {
			['shell_range'] = 3000,
		},
	},
	['name'] = {
		['NATO'] = 'LD-3000',
	},
	['harm_detection_chance'] = 22,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['LD-3000_stationery'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_LD3000_stationary'] = {
			['fallback_range'] = 15000,
		},
	},
	['launchers'] = {
		['CH_LD3000_stationary'] = {
			['shell_range'] = 3000,
		},
	},
	['name'] = {
		['NATO'] = 'LD-3000',
	},
	['harm_detection_chance'] = 22,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['HQ-22'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_HQ22_STR'] = {
		},
		['CH_HQ22_SR'] = {
		},
	},
	['launchers'] = {
		['CH_HQ22_LN'] = {
		},
	},
	['name']  = {
		['NATO'] = 'HQ-22 (FK-3)'
	},
	['harm_detection_chance'] = 92,
	['can_engage_harm'] = true
}	

	

--[[

--]]

end




do
-- this file contains the definitions for the CurrentHill Germany Military Asset Pack: https://www.currenthill.com/germany

samTypesDB['FlaRakRad'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_FlaRakRad'] = {
		},
	},
	['launchers'] = {
		['CH_FlaRakRad'] = {
		},
	},
	['name'] = {
		['NATO'] = 'FlaRakRad',
	},
	['harm_detection_chance'] = 32,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['Skynex SPAAG'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_SkynexHX'] = {
			['fallback_range'] = 50000,
		},
	},
	['launchers'] = {
		['CH_SkynexHX'] = {
			['shell_range'] = 3500,
		},
	},
	['name'] = {
		['NATO'] = 'Skynex SPAAGM',
	},
	['harm_detection_chance'] = 22,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 3
	
}

samTypesDB['Wiesel Ozelot'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_Wiesel2Ozelot'] = {
			['trackingRadar'] = true,
			['fallback_range'] = 20000,
		},
	},
	['launchers'] = {
		['CH_Wiesel2Ozelot'] = {
		},
	},
	['name'] = {
		['NATO'] = 'Ozelot',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = false,
	['fire_on_march'] = true
	
}

samTypesDB['Boxer SPAAGM'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_BoxerSkyranger'] = {
			['fallback_range'] = 20000,
		},
	},
	['launchers'] = {
		['CH_BoxerSkyranger'] = {
			['shell_range'] = 3000,
		},
	},
	['name'] = {
		['NATO'] = 'Boxer SPAAGM',
	},
	['harm_detection_chance'] = 30,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['Skynex C-RAM'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_Skyshield_FCU'] = {
			['fallback_range'] = 20000,
		},
	},
	['launchers'] = {
		['CH_Skyshield_Gun'] = {
			['shell_range'] = 3500,
		},
	},
	['name']  = {
		['NATO'] = 'Skynex C-RAM'
	},
	['harm_detection_chance'] = 28,
	['can_engage_harm'] = true,
	['arm_capacity'] = 3
}	

samTypesDB['IRIS-T SML'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_TRML4D'] = {
			['fallback_range'] = 250000,
		},
	},
	['misc'] = {
		['CH_IRIST_SLM_C2'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_IRIST_SLM'] = {
		},
	},
	['name']  = {
		['NATO'] = 'IRIS-T SLM'
	},
	['harm_detection_chance'] = 79,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}	

-- CH_MIM104_*_KAT1 Patriot units are unified under samTypesDB['MIM-104_US']
-- (identical SAM-10 Guardian metadata) so mixed HEMTT+KAT1 batteries match deterministically.

--[[

--]]

end




do
-- this file contains the definitions for the CurrentHill Russian Military Asset Pack: https://www.currenthill.com/russia

samTypesDB['2S38'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_2S38'] = {
			['fallback_range'] = 12000,
		},
	},
	['launchers'] = {
		['CH_2S38'] = {
			['shell_range'] = 5000,
		},
	},
	['name'] = {
		['NATO'] = '2S38',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2,
	['shells_per_engagement'] = 20
	
}

samTypesDB['2S38_LG'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_2S38_LG'] = {
			['fallback_range'] = 12000,
		},
	},
	['launchers'] = {
		['CH_2S38_LG'] = {
			['shell_range'] = 8000,
		},
	},
	['name'] = {
		['NATO'] = '2S38',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2,
	['shells_per_engagement'] = 20
	
}

samTypesDB['Pantsir-S1'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['PantsirS1'] = {
		},
	},
	['launchers'] = {
		['PantsirS1'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-22 Greyhound',
	},
	['harm_detection_chance'] = 75,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['Pantsir-S2'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['PantsirS2'] = {
		},
		['CH_PantsirS2'] = {
		},
	},
	['launchers'] = {
		['PantsirS2'] = {
		},
		['CH_PantsirS2'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-22 Greyhound',
	},
	['harm_detection_chance'] = 75,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['Tor-M2'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['TorM2'] = {
		},
	},
	['launchers'] = {
		['TorM2'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-15C "Gauntlet',
	},
	['harm_detection_chance'] = 80,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['Tor-M2K'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['TorM2K'] = {
		},
		['CH_TorM2K'] = {
		},
	},
	['launchers'] = {
		['TorM2K'] = {
		},
		['CH_TorM2K'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-15D "Gauntlet',
	},
	['harm_detection_chance'] = 80,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['Tor-M2M'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['TorM2M'] = {
		},
	},
	['launchers'] = {
		['TorM2M'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-15E "Gauntlet',
	},
	['harm_detection_chance'] = 85,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 4
	
}

samTypesDB['S-350'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_S350_96L6'] = {
			['name'] = {
				['NATO'] = '',
			},
		},
		['CH_S350_50N6'] = {
			['name'] = {
				['NATO'] = '',
			},
		},
	},
	['misc'] = {
		['CH_S350_50K6'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_S350_50P6_9M96D'] = {
		},
		['CH_S350_50P6_9M100'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-27 Sizzler'
	},
	['harm_detection_chance'] = 95,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}	

samTypesDB['Buk-M3'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_BukM3_9S18M13'] = {
			['name'] = {
				['NATO'] = 'Snow Drift',
			},
		},
	},
	['trackingRadar'] = {
		['CH_BukM3_9S36M'] = {
		},
	},
	['misc'] = {
		['CH_BukM3_9S510M'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_BukM3_9A317M'] = {
		},
		['CH_BukM3_9A317MA'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SA-27 Gollum'
	},
	['harm_detection_chance'] = 92,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}	

samTypesDB['CH_9K35'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_9K35'] = {
		},
	},
	['name'] = {
		['NATO'] = 'SA-13 Gopher',
	},
	['harm_detection_chance'] = 5,
	['fire_on_march'] = true
}

samTypesDB['CH_ZSU234'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_ZSU234'] = {
			['fallback_range'] = 20000,
		},
	},
	['launchers'] = {
		['CH_ZSU234'] = {
			['shell_range'] = 2500,
		},
	},
	['name'] = {
		['NATO'] = 'Shilka',
	},
	['harm_detection_chance'] = 10,
	['fire_on_march'] = true,
	['shells_per_engagement'] = 40
}

--[[

--]]

end




do
-- this file contains the definitions for the CurrentHill Swedish Military Asset Pack: https://www.currenthill.com/sweden
-- Supports both CH 1.5.0 CH_-prefixed GT.Name unit IDs and legacy unprefixed aliases.

local unde23SearchRadars = {
	['CH_UndE23'] = {
		['name'] = {
			['NATO'] = 'UndE 23',
		},
		['fallback_range'] = 300000,
	},
	['UndE23'] = {
		['name'] = {
			['NATO'] = 'UndE 23',
		},
		['fallback_range'] = 300000,
	},
}

samTypesDB['LvS-103'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_LvS-103_PM103'] = {
			['name'] = {
				['NATO'] = 'PM 103',
			},
			['fallback_range'] = 200000,
		},
		['CH_LvS-103_PM103_HX'] = {
			['name'] = {
				['NATO'] = 'PM 103',
			},
			['fallback_range'] = 200000,
		},
		['LvS-103_PM103'] = {
			['name'] = {
				['NATO'] = 'PM 103',
			},
			['fallback_range'] = 200000,
		},
		['LvS-103_PM103_HX'] = {
			['name'] = {
				['NATO'] = 'PM 103',
			},
			['fallback_range'] = 200000,
		},
	},
	['misc'] = {
		['CH_LvS-103_StriE103'] = {
			['required'] = true,
		},
		['CH_LvS-103_Elverk103'] = {
			['required'] = true,
		},
		['LvS-103_StriE103'] = {
			['required'] = true,
		},
		['LvS-103_Elverk103'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_LvS-103_Lavett103_Rb103A'] = {},
		['CH_LvS-103_Lavett103_Rb103B'] = {},
		['CH_LvS-103_Lavett103_HX_Rb103A'] = {},
		['CH_LvS-103_Lavett103_HX_Rb103B'] = {},
		['LvS-103_Lavett103_Rb103A'] = {},
		['LvS-103_Lavett103_Rb103B'] = {},
		['LvS-103_Lavett103_HX_Rb103A'] = {},
		['LvS-103_Lavett103_HX_Rb103B'] = {},
	},
	['name'] = {
		['NATO'] = 'LvS-103 Patriot',
	},
	['harm_detection_chance'] = 95,
	['can_engage_harm'] = true
}

samTypesDB['RBS-98_UndE23'] = {
	['type'] = 'complex',
	['searchRadar'] = unde23SearchRadars,
	['launchers'] = {
		['CH_RBS-98'] = {},
		['RBS-98'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 98',
	},
	['harm_detection_chance'] = 70,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}

samTypesDB['RBS-90_UndE23'] = {
	['type'] = 'complex',
	['searchRadar'] = unde23SearchRadars,
	['launchers'] = {
		['CH_RBS-90'] = {},
		['RBS-90'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 90',
	},
	['harm_detection_chance'] = 50,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}

samTypesDB['RBS-70_UndE23'] = {
	['type'] = 'complex',
	['searchRadar'] = unde23SearchRadars,
	['launchers'] = {
		['CH_RBS-70'] = {},
		['RBS-70'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 70',
	},
	['harm_detection_chance'] = 40,
	['can_engage_harm'] = false
}

-- Standalone SHORAD fallbacks when RBS-98/90/70 deploy without UndE 23
samTypesDB['CH_RBS-98'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_RBS-98'] = {},
		['RBS-98'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 98',
	},
	['harm_detection_chance'] = 15,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
}

samTypesDB['CH_RBS-90'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_RBS-90'] = {},
		['RBS-90'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 90',
	},
	['harm_detection_chance'] = 15,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}

samTypesDB['CH_RBS-70'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_RBS-70'] = {},
		['RBS-70'] = {},
	},
	['name'] = {
		['NATO'] = 'RBS 70',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = false
}

samTypesDB['CH_UndE23'] = {
	['type'] = 'ewr',
	['searchRadar'] = unde23SearchRadars,
	['harm_detection_chance'] = 70
}

samTypesDB['CH_LvKv9040'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_LvKv9040'] = {
			['fallback_range'] = 15000,
		},
		['LvKv9040'] = {
			['fallback_range'] = 15000,
		},
	},
	['launchers'] = {
		['CH_LvKv9040'] = {
			['shell_range'] = 4000,
		},
		['LvKv9040'] = {
			['shell_range'] = 4000,
		},
	},
	['name'] = {
		['NATO'] = 'Lvkv 9040',
	},
	['harm_detection_chance'] = 20,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2,
	['shells_per_engagement'] = 20
}

end

do
-- this file contains the definitions for the CurrentHill UK Military Asset Pack: https://www.currenthill.com/uk

samTypesDB['CH_StormerHVM'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_StormerHVM'] = {
			['fallback_range'] = 7500,
		},
	},
	['name'] = {
		['NATO'] = 'Stormer HVM',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['Sky Sabre'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_SkySabreGiraffe'] = {
		},
	},
	['misc'] = {
		['CH_SkySabreC2'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_SkySabre'] = {
		},
	},
	['name']  = {
		['NATO'] = 'Sky Sabre'
	},
	['harm_detection_chance'] = 59,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}	

--[[

--]]

end




do
-- this file contains the definitions for the CurrentHill USA Military Asset Pack: https://www.currenthill.com/usa

samTypesDB['Centurion_C_RAM'] = {
	['type'] = 'single',
	['searchRadar'] = {
		['CH_Centurion_C_RAM'] = {
			['fallback_range'] = 20000,
		},
	},
	['launchers'] = {
		['CH_Centurion_C_RAM'] = {
			['shell_range'] = 2000,
		},
	},
	['name'] = {
		['NATO'] = 'Centurion',
	},
	['harm_detection_chance'] = 38,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['LAV_AD'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_LAVAD'] = {
			['shell_range'] = 2500,
		},
	},
	['name'] = {
		['NATO'] = 'LAV-AD',
	},
	['harm_detection_chance'] = 5,
	['can_engage_harm'] = true,
	['fire_on_march'] = true,
	['arm_capacity'] = 2
	
}

samTypesDB['MIM-104_US'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['MIM104_ANMPQ65'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['MIM104_ANMPQ65_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['MIM104_ANMPQ65A'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['MIM104_ANMPQ65A_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['MIM104_LTAMDS'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['MIM104_LTAMDS_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_ANMPQ65'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_ANMPQ65_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_ANMPQ65A'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_ANMPQ65A_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_LTAMDS'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_LTAMDS_HEMTT'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
		['CH_MIM104_ANMPQ53_KAT1'] = {
			['name'] = {
				['NATO'] = 'Fire Finder',
			},
		},
	},
	['misc'] = {
		['MIM104_ECS'] = {
			['required'] = true,
		},
		['MIM104_EPP'] = {
			['required'] = true,
		},
		['CH_MIM104_ECS'] = {
			['required'] = true,
		},
		['CH_MIM104_EPP'] = {
			['required'] = true,
		},
		['CH_MIM104_ECS_KAT1'] = {
			['required'] = true,
		},
		['CH_MIM104_EPP_KAT1'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['MIM104_M903_PAC2'] = {
		},
		['MIM104_M903_PAC2_HEMTT'] = {
		},
		['MIM104_M903_PAC3'] = {
		},
		['MIM104_M903_PAC3_HEMTT'] = {
		},
		['CH_MIM104_M903_PAC2'] = {
		},
		['CH_MIM104_M903_PAC2_HEMTT'] = {
		},
		['CH_MIM104_M903_PAC3'] = {
		},
		['CH_MIM104_M903_PAC3_HEMTT'] = {
		},
		['CH_MIM104_M901_PAC2_KAT1'] = {
		},
	},
	['name']  = {
		['NATO'] = 'SAM-10 Guardian'
	},
	['harm_detection_chance'] = 95,
	['can_engage_harm'] = true
}	

samTypesDB['NASAMS_CH'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_NASAMS3_SR'] = {
		},
	},
	['misc'] = {
		['CH_NASAMS3_CP'] = {
			['required'] = false,
		},
	},
	['launchers'] = {
		['CH_NASAMS3_LN_AMRAAM_ER'] = {
		},
		['CH_NASAMS3_LN_AIM9X2'] = {
		},
	},
	['name']  = {
		['NATO'] = 'NASAMS'
	},
	['harm_detection_chance'] = 86,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}	

-- Standalone SHORAD fallback for CH_NASAMS3_LN_AIM9X2 without CH_NASAMS3_SR (e.g. mixed C-RAM + AIM-9X2 PD groups)
samTypesDB['NASAMS_CH_AIM9X2'] = {
	['type'] = 'single',
	['launchers'] = {
		['CH_NASAMS3_LN_AIM9X2'] = {
		},
	},
	['name'] = {
		['NATO'] = 'NASAMS AIM-9X',
	},
	['harm_detection_chance'] = 15,
	['can_engage_harm'] = true,
	['arm_capacity'] = 2
}

samTypesDB['THAAD'] = {
	['type'] = 'complex',
	['searchRadar'] = {
		['CH_THAAD_ANTPY2'] = {
		},
	},
	['misc'] = {
		['CH_THAAD_TFCC'] = {
			['required'] = true,
		},
	},
	['launchers'] = {
		['CH_THAAD_M1120'] = {
		},
	},
	['name']  = {
		['NATO'] = 'THAAD'
	},
	['harm_detection_chance'] = 98,
	['can_engage_harm'] = true
}	

--[[

--]]

end




do
-- this file contains the definitions for the CurrentHill Turkey Military Asset Pack: https://www.currenthill.com/turkey
-- Audited against CH Military Asset Pack Turkey v2.0.0:
--   Currently contains only the TB-2 UCAV aircraft (with MAM-C / MAM-L laser-guided munitions)
--   and no ground SAM, EWR, or C-RAM units.
--   Add future CurrentHill Turkey air-defense unit definitions to samTypesDB below when released.

end

do

SkynetIADSLogger = {}
SkynetIADSLogger.__index = SkynetIADSLogger

function SkynetIADSLogger:create(iads)
	local logger = {}
	setmetatable(logger, SkynetIADSLogger)
	logger.debugOutput = {}
	logger.debugOutput.IADSStatus = false
	logger.debugOutput.samWentDark = false
	logger.debugOutput.contacts = false
	logger.debugOutput.radarWentLive = false
	logger.debugOutput.jammerProbability = false
	logger.debugOutput.addedEWRadar = false
	logger.debugOutput.addedSAMSite = false
	logger.debugOutput.warnings = true
	logger.debugOutput.harmDefence = false
	logger.debugOutput.samSiteStatusEnvOutput = false
	logger.debugOutput.earlyWarningRadarStatusEnvOutput = false
	logger.debugOutput.commandCenterStatusEnvOutput = false
	logger.iads = iads
	return logger
end

function SkynetIADSLogger:getDebugSettings()
	return self.debugOutput
end

function SkynetIADSLogger:printOutput(output, typeWarning)
	if typeWarning == true and self:getDebugSettings().warnings or typeWarning == nil then
		if typeWarning == true then
			output = "WARNING: "..output
		end
		trigger.action.outText(output, 4)
	end
end

function SkynetIADSLogger:printOutputToLog(output)
	env.info("SKYNET: "..output, 4)
end

function SkynetIADSLogger:printEarlyWarningRadarStatus()
	local ewRadars = self.iads:getEarlyWarningRadars()
	self:printOutputToLog("------------------------------------------ EW RADAR STATUS: "..self.iads:getCoalitionString().." -------------------------------")
	for i = 1, #ewRadars do
		local ewRadar = ewRadars[i]
		local numConnectionNodes = #ewRadar:getConnectionNodes()
		local numPowerSources = #ewRadar:getPowerSources()
		local isActive = ewRadar:isActive()
		local connectionNodes = ewRadar:getConnectionNodes()
		local firstRadar = nil
		local radars = ewRadar:getRadars()
		
		--get the first existing radar to prevent issues in calculating the distance later on:
		for i = 1, #radars do
			if radars[i]:isExist() then
				firstRadar = radars[i]
				break
			end
		
		end
		local numDamagedConnectionNodes = 0
		
		
		for j = 1, #connectionNodes do
			local connectionNode = connectionNodes[j]
			if connectionNode:isExist() == false then
				numDamagedConnectionNodes = numDamagedConnectionNodes + 1
			end
		end
		local intactConnectionNodes = numConnectionNodes - numDamagedConnectionNodes
		
		local powerSources = ewRadar:getPowerSources()
		local numDamagedPowerSources = 0
		for j = 1, #powerSources do
			local powerSource = powerSources[j]
			if powerSource:isExist() == false then
				numDamagedPowerSources = numDamagedPowerSources + 1
			end
		end
		local intactPowerSources = numPowerSources - numDamagedPowerSources 
		
		local detectedTargets = ewRadar:getDetectedTargets()
		local samSitesInCoveredArea = ewRadar:getChildRadars()
		
		local unitName = "DESTROYED"
		
		if ewRadar:getDCSRepresentation():isExist() then
			unitName = ewRadar:getDCSName()
		end
		
		self:printOutputToLog("UNIT: "..unitName.." | TYPE: "..ewRadar:getNatoName())
		self:printOutputToLog("ACTIVE: "..tostring(isActive).."| DETECTED TARGETS: "..#detectedTargets.." | DEFENDING HARM: "..tostring(ewRadar:isDefendingHARM()))
		if numConnectionNodes > 0 then
			self:printOutputToLog("CONNECTION NODES: "..numConnectionNodes.." | DAMAGED: "..numDamagedConnectionNodes.." | INTACT: "..intactConnectionNodes)
		else
			self:printOutputToLog("NO CONNECTION NODES SET")
		end
		if numPowerSources > 0 then
			self:printOutputToLog("POWER SOURCES : "..numPowerSources.." | DAMAGED:"..numDamagedPowerSources.." | INTACT: "..intactPowerSources)
		else
			self:printOutputToLog("NO POWER SOURCES SET")
		end
		
		self:printOutputToLog("SAM SITES IN COVERED AREA: "..#samSitesInCoveredArea)
		for j = 1, #samSitesInCoveredArea do
			local samSiteCovered = samSitesInCoveredArea[j]
			self:printOutputToLog(samSiteCovered:getDCSName())
		end
		
		for j = 1, #detectedTargets do
			local contact = detectedTargets[j]
			if firstRadar ~= nil and firstRadar:isExist() then
				local distance = mist.utils.round(mist.utils.metersToNM(ewRadar:getDistanceInMetersToContact(firstRadar:getDCSRepresentation(), contact:getPosition().p)), 2)
				self:printOutputToLog("CONTACT: "..contact:getName().." | TYPE: "..contact:getTypeName().." | DISTANCE NM: "..distance)
			end
		end
		
		self:printOutputToLog("---------------------------------------------------")
		
	end

end

function SkynetIADSLogger:getMetaInfo(abstractElementSupport)
	local info = {}
	info.numSources = #abstractElementSupport
	info.numDamagedSources = 0
	info.numIntactSources = 0
	for j = 1, #abstractElementSupport do
		local source = abstractElementSupport[j]
		if source:isExist() == false then
			info.numDamagedSources = info.numDamagedSources + 1
		end
	end
	info.numIntactSources = info.numSources - info.numDamagedSources
	return info
end

function SkynetIADSLogger:printSAMSiteStatus()
	local samSites = self.iads:getSAMSites()
	
	self:printOutputToLog("------------------------------------------ SAM STATUS: "..self.iads:getCoalitionString().." -------------------------------")
	for i = 1, #samSites do
		local samSite = samSites[i]
		local numConnectionNodes = #samSite:getConnectionNodes()
		local numPowerSources = #samSite:getPowerSources()
		local isAutonomous = samSite:getAutonomousState()
		local isActive = samSite:isActive()
		
		local connectionNodes = samSite:getConnectionNodes()
		local firstRadar = samSite:getRadars()[1]
		local numDamagedConnectionNodes = 0
		for j = 1, #connectionNodes do
			local connectionNode = connectionNodes[j]
			if connectionNode:isExist() == false then
				numDamagedConnectionNodes = numDamagedConnectionNodes + 1
			end
		end
		local intactConnectionNodes = numConnectionNodes - numDamagedConnectionNodes
		
		local powerSources = samSite:getPowerSources()
		local numDamagedPowerSources = 0
		for j = 1, #powerSources do
			local powerSource = powerSources[j]
			if powerSource:isExist() == false then
				numDamagedPowerSources = numDamagedPowerSources + 1
			end
		end
		local intactPowerSources = numPowerSources - numDamagedPowerSources 
		
		local detectedTargets = samSite:getDetectedTargets()
		
		local samSitesInCoveredArea = samSite:getChildRadars()
		
		local engageAirWeapons = samSite:getCanEngageAirWeapons()
		
		local engageHARMS = samSite:getCanEngageHARM()
		
		local hasAmmo = samSite:hasRemainingAmmo()
		
		self:printOutputToLog("GROUP: "..samSite:getDCSName().." | TYPE: "..samSite:getNatoName())
		self:printOutputToLog("ACTIVE: "..tostring(isActive).." | AUTONOMOUS: "..tostring(isAutonomous).." | IS ACTING AS EW: "..tostring(samSite:getActAsEW()).." | CAN ENGAGE AIR WEAPONS : "..tostring(engageAirWeapons).." | CAN ENGAGE HARMS : "..tostring(engageHARMS).." | HAS AMMO: "..tostring(hasAmmo).." | DETECTED TARGETS: "..#detectedTargets.." | DEFENDING HARM: "..tostring(samSite:isDefendingHARM()).." | MISSILES IN FLIGHT: "..tostring(samSite:getNumberOfMissilesInFlight()))
		
		if numConnectionNodes > 0 then
			self:printOutputToLog("CONNECTION NODES: "..numConnectionNodes.." | DAMAGED: "..numDamagedConnectionNodes.." | INTACT: "..intactConnectionNodes)
		else
			self:printOutputToLog("NO CONNECTION NODES SET")
		end
		if numPowerSources > 0 then
			self:printOutputToLog("POWER SOURCES : "..numPowerSources.." | DAMAGED:"..numDamagedPowerSources.." | INTACT: "..intactPowerSources)
		else
			self:printOutputToLog("NO POWER SOURCES SET")
		end
		
		self:printOutputToLog("SAM SITES IN COVERED AREA: "..#samSitesInCoveredArea)
		for j = 1, #samSitesInCoveredArea do
			local samSiteCovered = samSitesInCoveredArea[j]
			self:printOutputToLog(samSiteCovered:getDCSName())
		end
		
		for j = 1, #detectedTargets do
			local contact = detectedTargets[j]
			if firstRadar ~= nil and firstRadar:isExist() then
				local distance = mist.utils.round(mist.utils.metersToNM(samSite:getDistanceInMetersToContact(firstRadar:getDCSRepresentation(), contact:getPosition().p)), 2)
				self:printOutputToLog("CONTACT: "..contact:getName().." | TYPE: "..contact:getTypeName().." | DISTANCE NM: "..distance)
			end
		end
		
		self:printOutputToLog("---------------------------------------------------")
	end
end

function SkynetIADSLogger:printCommandCenterStatus()
	local commandCenters = self.iads:getCommandCenters()
	self:printOutputToLog("------------------------------------------ COMMAND CENTER STATUS: "..self.iads:getCoalitionString().." -------------------------------")
	
	for i = 1, #commandCenters do
		local commandCenter = commandCenters[i]
		local numConnectionNodes = #commandCenter:getConnectionNodes()
		local powerSourceInfo = self:getMetaInfo(commandCenter:getPowerSources())
		local connectionNodeInfo = self:getMetaInfo(commandCenter:getConnectionNodes())
		self:printOutputToLog("GROUP: "..commandCenter:getDCSName().." | TYPE: "..commandCenter:getNatoName())
		if connectionNodeInfo.numSources > 0 then
			self:printOutputToLog("CONNECTION NODES: "..connectionNodeInfo.numSources.." | DAMAGED: "..connectionNodeInfo.numDamagedSources.." | INTACT: "..connectionNodeInfo.numIntactSources)
		else
			self:printOutputToLog("NO CONNECTION NODES SET")
		end
		if powerSourceInfo.numSources > 0 then
			self:printOutputToLog("POWER SOURCES : "..powerSourceInfo.numSources.." | DAMAGED: "..powerSourceInfo.numDamagedSources.." | INTACT: "..powerSourceInfo.numIntactSources)
		else
			self:printOutputToLog("NO POWER SOURCES SET")
		end
		self:printOutputToLog("---------------------------------------------------")
	end
end

function SkynetIADSLogger:printSystemStatus()	

	if self:getDebugSettings().IADSStatus or self:getDebugSettings().contacts then
		local coalitionStr = self.iads:getCoalitionString()
		self:printOutput("---- IADS: "..coalitionStr.." ------")
	end
	
	if self:getDebugSettings().IADSStatus then

		local commandCenters = self.iads:getCommandCenters()
		local numComCenters = #commandCenters
		local numDestroyedComCenters = 0
		local numComCentersNoPower = 0
		local numComCentersNoConnectionNode = 0
		local numIntactComCenters = 0
		for i = 1, #commandCenters do
			local commandCenter = commandCenters[i]
			if commandCenter:hasWorkingPowerSource() == false then
				numComCentersNoPower = numComCentersNoPower + 1
			end
			if commandCenter:hasActiveConnectionNode() == false then
				numComCentersNoConnectionNode = numComCentersNoConnectionNode + 1
			end
			if commandCenter:isDestroyed() == false then
				numIntactComCenters = numIntactComCenters + 1
			end
		end
		
		numDestroyedComCenters = numComCenters - numIntactComCenters
		
		
		self:printOutput("COMMAND CENTERS: "..numComCenters.." | Destroyed: "..numDestroyedComCenters.." | NoPowr: "..numComCentersNoPower.." | NoCon: "..numComCentersNoConnectionNode)
	
		local ewNoPower = 0
		local earlyWarningRadars = self.iads:getEarlyWarningRadars()
		local ewTotal = #earlyWarningRadars
		local ewNoConnectionNode = 0
		local ewActive = 0
		local ewRadarsInactive = 0

		for i = 1, #earlyWarningRadars do
			local ewRadar = earlyWarningRadars[i]
			if ewRadar:hasWorkingPowerSource() == false then
				ewNoPower = ewNoPower + 1
			end
			if ewRadar:hasActiveConnectionNode() == false then
				ewNoConnectionNode = ewNoConnectionNode + 1
			end
			if ewRadar:isActive() then
				ewActive = ewActive + 1
			end
		end
		
		ewRadarsInactive = ewTotal - ewActive	
		local numEWRadarsDestroyed = #self.iads:getDestroyedEarlyWarningRadars()
		self:printOutput("EW: "..ewTotal.." | On: "..ewActive.." | Off: "..ewRadarsInactive.." | Destroyed: "..numEWRadarsDestroyed.." | NoPowr: "..ewNoPower.." | NoCon: "..ewNoConnectionNode)
		
		local samSitesInactive = 0
		local samSitesActive = 0
		local samSites = self.iads:getSAMSites()
		local samSitesTotal = #samSites
		local samSitesNoPower = 0
		local samSitesNoConnectionNode = 0
		local samSitesOutOfAmmo = 0
		local samSiteAutonomous = 0
		local samSiteRadarDestroyed = 0
		for i = 1, #samSites do
			local samSite = samSites[i]
			if samSite:hasWorkingPowerSource() == false then
				samSitesNoPower = samSitesNoPower + 1
			end
			if samSite:hasActiveConnectionNode() == false then
				samSitesNoConnectionNode = samSitesNoConnectionNode + 1
			end
			if samSite:isActive() then
				samSitesActive = samSitesActive + 1
			end
			if samSite:hasRemainingAmmo() == false then
				samSitesOutOfAmmo = samSitesOutOfAmmo + 1
			end
			if samSite:getAutonomousState() == true then
				samSiteAutonomous = samSiteAutonomous + 1
			end
			if samSite:hasWorkingRadar() == false then
				samSiteRadarDestroyed = samSiteRadarDestroyed + 1
			end
		end
		
		samSitesInactive = samSitesTotal - samSitesActive
		self:printOutput("SAM: "..samSitesTotal.." | On: "..samSitesActive.." | Off: "..samSitesInactive.." | Autonm: "..samSiteAutonomous.." | Raddest: "..samSiteRadarDestroyed.." | NoPowr: "..samSitesNoPower.." | NoCon: "..samSitesNoConnectionNode.." | NoAmmo: "..samSitesOutOfAmmo)
	end
	
	if self:getDebugSettings().contacts then
		local contacts = self.iads:getContacts()
		if contacts then
			for i = 1, #contacts do
				local contact = contacts[i]
					self:printOutput("CONTACT: "..contact:getName().." | TYPE: "..contact:getTypeName().." | GS: "..tostring(contact:getGroundSpeedInKnots()).." | LAST SEEN: "..contact:getAge())
			end
		end
	end
	
	if self:getDebugSettings().commandCenterStatusEnvOutput then
		self:printCommandCenterStatus()
	end

	if self:getDebugSettings().earlyWarningRadarStatusEnvOutput then
		self:printEarlyWarningRadarStatus()
	end
	
	if self:getDebugSettings().samSiteStatusEnvOutput then
		self:printSAMSiteStatus()
	end

end

end

do

SkynetIADS = {}
SkynetIADS.__index = SkynetIADS

SkynetIADS.database = samTypesDB
SkynetIADS.RED_EVALUATE_BASE_OFFSET_SECONDS = 1.0
SkynetIADS.BLUE_EVALUATE_STAGGER_SECONDS = 2.5
SkynetIADS.NEUTRAL_EVALUATE_STAGGER_SECONDS = 1.25

function SkynetIADS:create(name)
	local iads = {}
	setmetatable(iads, SkynetIADS)
	_G.SkynetDarkGroups = _G.SkynetDarkGroups or {}
	iads.radioMenu = nil
	iads.earlyWarningRadars = {}
	iads.samSites = {}
	iads.commandCenters = {}
	iads.ewRadarScanMistTaskID = nil
	iads.coalition = nil
	iads.contacts = {}
	iads.contactsByName = {}
	iads.contactsIndexByName = {}
	iads.contactsIndexRef = iads.contacts
	iads.contactsIndexedLen = 0
	iads.contactsFirstRef = nil
	iads.contactsLastRef = nil
	iads.maxTargetAge = 32
	iads.name = name
	iads.harmDetection = SkynetIADSHARMDetection:create(iads)
	iads.logger = SkynetIADSLogger:create(iads)
	if iads.name == nil then
		iads.name = ""
	end
	iads.contactUpdateInterval = 5
	iads.useLegacyAIOnOffForStationaryHARM = false
	iads.harmScanStaggerIndex = 0
	iads.eventHandlerActive = true
	iads.launcherByUnitName = {}
	iads.launcherByUnitId = {}
	iads.deadSubscribersByName = {}
	iads.deadSubscribersById = {}
	iads.elementsByGroupName = {}
	world.addEventHandler(iads)
	return iads
end

function SkynetIADS:setUseLegacyAIOnOffForStationaryHARM(state)
	local normalized = SkynetIADSAbstractRadarElement and SkynetIADSAbstractRadarElement.normalizeBoolean and SkynetIADSAbstractRadarElement.normalizeBoolean(state)
	if normalized ~= nil then
		self.useLegacyAIOnOffForStationaryHARM = normalized
	elseif state == true or state == false then
		self.useLegacyAIOnOffForStationaryHARM = state
	end
	return self
end

function SkynetIADS:getUseLegacyAIOnOffForStationaryHARM()
	return self.useLegacyAIOnOffForStationaryHARM == true
end

function SkynetIADS:getEvaluateContactsStartTime()
	local now = (timer and timer.getTime and timer.getTime()) or 0
	local base = now + SkynetIADS.RED_EVALUATE_BASE_OFFSET_SECONDS
	if self.coalitionID == coalition.side.BLUE then
		return base + SkynetIADS.BLUE_EVALUATE_STAGGER_SECONDS
	elseif self.coalitionID == coalition.side.NEUTRAL then
		return base + SkynetIADS.NEUTRAL_EVALUATE_STAGGER_SECONDS
	end
	return base
end

function SkynetIADS:getNextHarmScanStartTime(interval)
	local step = interval or 2
	local slots = 8
	local idx = self.harmScanStaggerIndex or 0
	self.harmScanStaggerIndex = idx + 1
	local now = (timer and timer.getTime and timer.getTime()) or 0
	local offset = 0.1 + ((idx % slots) * (step / slots))
	return now + offset
end

local function insertUnique(list, item)
	for i = 1, #list do
		if list[i] == item then
			return
		end
	end
	table.insert(list, item)
end

local function removeValue(list, item)
	for i = #list, 1, -1 do
		if list[i] == item then
			table.remove(list, i)
		end
	end
end

function SkynetIADS:registerDeadSubscriberObject(dcsObject, element)
	if dcsObject == nil or element == nil then
		return
	end
	if dcsObject.getName then
		local ok, objName = pcall(function() return dcsObject:getName() end)
		if ok and objName and objName ~= "" then
			local list = self.deadSubscribersByName[objName]
			if not list then
				list = {}
				self.deadSubscribersByName[objName] = list
			end
			insertUnique(list, element)
		end
	end
	if dcsObject.id_ ~= nil then
		local list = self.deadSubscribersById[dcsObject.id_]
		if not list then
			list = {}
			self.deadSubscribersById[dcsObject.id_] = list
		end
		insertUnique(list, element)
	end
end

function SkynetIADS:registerDeadSubscriber(dcsObject, element)
	if dcsObject == nil or element == nil then
		return
	end
	self:registerDeadSubscriberObject(dcsObject, element)
	if getmetatable(dcsObject) == Group and dcsObject.getUnits then
		local ok, units = pcall(function() return dcsObject:getUnits() end)
		if ok and type(units) == "table" then
			for i = 1, #units do
				self:registerDeadSubscriberObject(units[i], element)
			end
		end
	end
end

function SkynetIADS:registerElementLaunchers(element)
	if element == nil or not element.getLaunchers then
		return
	end
	local launchers = element:getLaunchers()
	if type(launchers) ~= "table" then
		return
	end
	for i = 1, #launchers do
		local launcher = launchers[i]
		local rep = launcher and launcher:getDCSRepresentation()
		if rep then
			local rec = { element = element, launcher = launcher }
			local uName = launcher:getName()
			if uName and uName ~= "" then
				self.launcherByUnitName[uName] = rec
			end
			if rep.id_ ~= nil then
				self.launcherByUnitId[rep.id_] = rec
			end
		end
	end
end

function SkynetIADS:registerRadarElement(element)
	if element == nil then
		return
	end
	self:registerDeadSubscriber(element:getDCSRepresentation(), element)
	self:registerElementLaunchers(element)
	local groupName = element.getGroupName and element:getGroupName() or element:getDCSName()
	if groupName and groupName ~= "" then
		local list = self.elementsByGroupName[groupName]
		if not list then
			list = {}
			self.elementsByGroupName[groupName] = list
		end
		insertUnique(list, element)
		self:updateDarkGroupState(groupName)
	end
end

function SkynetIADS:isElementRegisteredInDarkGroupTracker(element, groupName)
	local list = self.elementsByGroupName and self.elementsByGroupName[groupName]
	if not list then
		return false
	end
	for i = 1, #list do
		if list[i] == element then
			return true
		end
	end
	return false
end

function SkynetIADS:updateDarkGroupState(groupName)
	_G.SkynetDarkGroups = _G.SkynetDarkGroups or {}
	if not groupName or groupName == "" then
		return
	end
	local elements = self.elementsByGroupName and self.elementsByGroupName[groupName]
	if not elements or #elements == 0 then
		_G.SkynetDarkGroups[groupName] = nil
		return
	end
	local hasAliveElement = false
	local anyLive = false
	for i = 1, #elements do
		local elem = elements[i]
		if elem and not elem:isDestroyed() then
			hasAliveElement = true
			if (elem.isNavalUnit and elem:isNavalUnit()) or (elem:isActive() and elem:hasWorkingPowerSource()) then
				anyLive = true
				break
			end
		end
	end
	if not hasAliveElement or anyLive then
		_G.SkynetDarkGroups[groupName] = nil
	else
		_G.SkynetDarkGroups[groupName] = true
	end
end

function SkynetIADS:unregisterElement(element)
	if element == nil then
		return
	end
	for k, rec in pairs(self.launcherByUnitName) do
		if rec.element == element then
			self.launcherByUnitName[k] = nil
		end
	end
	for k, rec in pairs(self.launcherByUnitId) do
		if rec.element == element then
			self.launcherByUnitId[k] = nil
		end
	end
	for k, list in pairs(self.deadSubscribersByName) do
		removeValue(list, element)
		if #list == 0 then
			self.deadSubscribersByName[k] = nil
		end
	end
	for k, list in pairs(self.deadSubscribersById) do
		removeValue(list, element)
		if #list == 0 then
			self.deadSubscribersById[k] = nil
		end
	end
	local groupName = element.getGroupName and element:getGroupName() or element:getDCSName()
	if groupName and self.elementsByGroupName[groupName] then
		removeValue(self.elementsByGroupName[groupName], element)
		if #self.elementsByGroupName[groupName] == 0 then
			self.elementsByGroupName[groupName] = nil
		end
		self:updateDarkGroupState(groupName)
	elseif groupName and _G.SkynetDarkGroups then
		_G.SkynetDarkGroups[groupName] = nil
	end
end

function SkynetIADS:lookupLauncherRecord(initiator)
	if initiator == nil then
		return nil
	end
	local initId = initiator.id_
	if initId ~= nil then
		local byId = self.launcherByUnitId[initId]
		if byId then
			return byId
		end
	end
	local getNameFn = initiator.getName
	if getNameFn then
		local ok, uName = pcall(getNameFn, initiator)
		if ok and uName and self.launcherByUnitName[uName] then
			return self.launcherByUnitName[uName]
		end
	end
	return nil
end

function SkynetIADS:onEvent(event)
	if not self.eventHandlerActive or not event then
		return
	end
	local eventId = event.id
	if eventId == world.event.S_EVENT_SHOT then
		local rec = self:lookupLauncherRecord(event.initiator)
		if rec and rec.element then
			rec.element:weaponFired(event)
		end
		return
	end
	local shootingEndId = (world and world.event and world.event.S_EVENT_SHOOTING_END) or 24
	if eventId == shootingEndId then
		local rec = self:lookupLauncherRecord(event.initiator)
		if rec and rec.element and rec.element.onLauncherShootingEnd then
			rec.element:onLauncherShootingEnd(event, rec.launcher)
		end
		return
	end
	if eventId == world.event.S_EVENT_DEAD then
		local initiator = event.initiator
		if initiator == nil then
			-- Synthetic dead event without initiator (e.g. legacy tests)
			for i = 1, #self.commandCenters do
				self.commandCenters[i]:onEvent(event)
			end
			for i = 1, #self.earlyWarningRadars do
				self.earlyWarningRadars[i]:onEvent(event)
			end
			for i = 1, #self.samSites do
				self.samSites[i]:onEvent(event)
			end
			return
		end
		local targets = {}
		local seen = {}
		local function collectFromList(list)
			if not list then return end
			for i = 1, #list do
				local elem = list[i]
				if elem and not seen[elem] then
					seen[elem] = true
					table.insert(targets, elem)
				end
			end
		end
		if initiator.getName then
			local ok, objName = pcall(function() return initiator:getName() end)
			if ok and objName then
				collectFromList(self.deadSubscribersByName[objName])
			end
		end
		if initiator.id_ ~= nil then
			collectFromList(self.deadSubscribersById[initiator.id_])
		end
		if initiator.getGroup then
			local ok, grp = pcall(function() return initiator:getGroup() end)
			if ok and grp and grp.getName then
				local ok2, gName = pcall(function() return grp:getName() end)
				if ok2 and gName then
					collectFromList(self.deadSubscribersByName[gName])
				end
			end
		end
		for i = 1, #targets do
			targets[i]:onEvent(event)
		end
		return
	end
end

function SkynetIADS:setUpdateInterval(interval)
	self.contactUpdateInterval = interval
end

function SkynetIADS:setCoalition(item)
	if item then
		local coalitionID = item:getCoalition()
		if self.coalitionID == nil then
			self.coalitionID = coalitionID
		end
		if self.coalitionID ~= coalitionID then
			self:printOutputToLog("element: "..item:getName().." has a different coalition than the IADS", true)
		end
	end
end

function SkynetIADS:addJammer(jammer)
	table.insert(self.jammers, jammer)
end

function SkynetIADS:getCoalition()
	return self.coalitionID
end

function SkynetIADS:getDestroyedEarlyWarningRadars()
	local destroyedSites = {}
	for i = 1, #self.earlyWarningRadars do
		local ewSite = self.earlyWarningRadars[i]
		if ewSite:isDestroyed() then
			table.insert(destroyedSites, ewSite)
		end
	end
	return destroyedSites
end

function SkynetIADS:getUsableAbstractRadarElemtentsOfTable(abstractRadarTable)
	local usable = {}
	for i = 1, #abstractRadarTable do
		local abstractRadarElement = abstractRadarTable[i]
		if abstractRadarElement:hasActiveConnectionNode() and abstractRadarElement:hasWorkingPowerSource() and abstractRadarElement:isDestroyed() == false then
			table.insert(usable, abstractRadarElement)
		end
	end
	return usable
end

function SkynetIADS:getUsableEarlyWarningRadars()
	return self:getUsableAbstractRadarElemtentsOfTable(self.earlyWarningRadars)
end

function SkynetIADS:createTableDelegator(units) 
	local sites = SkynetIADSTableDelegator:create()
	for i = 1, #units do
		local site = units[i]
		table.insert(sites, site)
	end
	return sites
end

function SkynetIADS:addEarlyWarningRadarsByPrefix(prefix)
	self:deactivateEarlyWarningRadars()
	self.earlyWarningRadars = {}
	for unitName, unit in pairs(mist.DBs.unitsByName) do
		local pos = self:findSubString(unitName, prefix)
		--somehow the MIST unit db contains StaticObject, we check to see we only add Units
		local unit = Unit.getByName(unitName)
		if pos and pos == 1 and unit then
			self:addEarlyWarningRadar(unitName)
		end
	end
	return self:createTableDelegator(self.earlyWarningRadars)
end

function SkynetIADS:addEarlyWarningRadar(earlyWarningRadarUnitName)
	local earlyWarningRadarUnit = Unit.getByName(earlyWarningRadarUnitName)
	if earlyWarningRadarUnit == nil then
		self:printOutputToLog("you have added an EW Radar that does not exist, check name of Unit in Setup and Mission editor: "..earlyWarningRadarUnitName, true)
		return
	end
	self:setCoalition(earlyWarningRadarUnit)
	local ewRadar = nil
	local category = earlyWarningRadarUnit:getDesc().category
	if category == Unit.Category.AIRPLANE or category == Unit.Category.SHIP then
		ewRadar = SkynetIADSAWACSRadar:create(earlyWarningRadarUnit, self)
	else
		ewRadar = SkynetIADSEWRadar:create(earlyWarningRadarUnit, self)
	end
	ewRadar:setupElements()
	ewRadar:setCachedTargetsMaxAge(self:getCachedTargetsMaxAge())	
	self:registerRadarElement(ewRadar)
	if ewRadar:isGroundUnit() and #ewRadar:getSearchRadars() > 0 then
		ewRadar:disableNativeEvasionOfARM()
	end
	-- for performance improvement, if iads is not scanning no update coverage update needs to be done, will be executed once when iads activates
	if self.ewRadarScanMistTaskID ~= nil then
		self:buildRadarCoverageForEarlyWarningRadar(ewRadar)
	end
	ewRadar:setActAsEW(true)
	ewRadar:setToCorrectAutonomousState()
	ewRadar:goLive()
	table.insert(self.earlyWarningRadars, ewRadar)
	if self:getDebugSettings().addedEWRadar then
			self:printOutputToLog("ADDED: "..ewRadar:getDescription())
	end
	return ewRadar
end

function SkynetIADS:getCachedTargetsMaxAge()
	return self.contactUpdateInterval
end

function SkynetIADS:getEarlyWarningRadars()
	return self:createTableDelegator(self.earlyWarningRadars)
end

function SkynetIADS:getEarlyWarningRadarByUnitName(unitName)
	for i = 1, #self.earlyWarningRadars do
		local ewRadar = self.earlyWarningRadars[i]
		if ewRadar:getDCSName() == unitName then
			return ewRadar
		end
	end
end

function SkynetIADS:findSubString(haystack, needle)
	return string.find(haystack, needle, 1, true)
end

function SkynetIADS:addSAMSitesByPrefix(prefix)
	self:deativateSAMSites()
	self.samSites = {}
	for groupName, groupData in pairs(mist.DBs.groupsByName) do
		local pos = self:findSubString(groupName, prefix)
		if pos and pos == 1 then
			--mist returns groups, units and, StaticObjects
			local dcsObject = Group.getByName(groupName)
			if dcsObject and dcsObject:isExist() then
				local units = dcsObject:getUnits()
				if units and units[1] and units[1]:isExist() and units[1]:isActive() then
					self:addSAMSite(groupName)
				end
			end
		end
	end
	return self:createTableDelegator(self.samSites)
end

function SkynetIADS:getSAMSitesByPrefix(prefix)
	local returnSams = {}
	for i = 1, #self.samSites do
		local samSite = self.samSites[i]
		local groupName = samSite:getDCSName()
		local pos = self:findSubString(groupName, prefix)
		if pos and pos == 1 then
			table.insert(returnSams, samSite)
		end
	end
	return self:createTableDelegator(returnSams)
end

function SkynetIADS:addSAMSite(samSiteName)
	local samSiteDCS = Group.getByName(samSiteName)
	if samSiteDCS == nil then
		self:printOutputToLog("you have added an SAM Site that does not exist, check name of Group in Setup and Mission editor: "..tostring(samSiteName), true)
		return
	end
	self:setCoalition(samSiteDCS)
	local samSite = SkynetIADSSamSite:create(samSiteDCS, self)
	samSite:setupElements()
	if samSite:getNatoName() == "UNKNOWN" then
		self:printOutputToLog("you have added an SAM site that Skynet IADS can not handle: "..samSite:getDCSName(), true)
		samSite:cleanUp()
	else
		self:registerRadarElement(samSite)
		samSite:disableNativeEvasionOfARM()
		samSite:setCanEngageAirWeapons(true)
		samSite:goLive()
		samSite:setCachedTargetsMaxAge(self:getCachedTargetsMaxAge())
		samSite:goDark()
		table.insert(self.samSites, samSite)
		if self:getDebugSettings().addedSAMSite then
			self:printOutputToLog("ADDED: "..samSite:getDescription())
		end
		-- for performance improvement, if iads is not scanning no update coverage update needs to be done, will be executed once when iads activates
		if self.ewRadarScanMistTaskID ~= nil then
			self:buildRadarCoverageForSAMSite(samSite)
		end
		return samSite
	end 
end

function SkynetIADS:getUsableSAMSites()
	return self:getUsableAbstractRadarElemtentsOfTable(self.samSites)
end

function SkynetIADS:getDestroyedSAMSites()
	local destroyedSites = {}
	for i = 1, #self.samSites do
		local samSite = self.samSites[i]
		if samSite:isDestroyed() then
			table.insert(destroyedSites, samSite)
		end
	end
	return destroyedSites
end

function SkynetIADS:getSAMSites()
	return self:createTableDelegator(self.samSites)
end

function SkynetIADS:getActiveSAMSites()
	local activeSAMSites = {}
	for i = 1, #self.samSites do
		if self.samSites[i]:isActive() then
			table.insert(activeSAMSites, self.samSites[i])
		end
	end
	return activeSAMSites
end

function SkynetIADS:getSAMSiteByGroupName(groupName)
	for i = 1, #self.samSites do
		local samSite = self.samSites[i]
		if samSite:getDCSName() == groupName then
			return samSite
		end
	end
end

function SkynetIADS:getSAMSitesByNatoName(natoName)
	local selectedSAMSites = SkynetIADSTableDelegator:create()
	for i = 1, #self.samSites do
		local samSite = self.samSites[i]
		if samSite:getNatoName() == natoName then
			table.insert(selectedSAMSites, samSite)
		end
	end
	return selectedSAMSites
end

function SkynetIADS:addCommandCenter(commandCenter)
	self:setCoalition(commandCenter)
	local comCenter = SkynetIADSCommandCenter:create(commandCenter, self)
	table.insert(self.commandCenters, comCenter)
	-- when IADS is active the radars will be added to the new command center. If it not active this will happen when radar coverage is built
	if self.ewRadarScanMistTaskID ~= nil then
		self:addRadarsToCommandCenters()
	end
	return comCenter
end

function SkynetIADS:isCommandCenterUsable()
	if #self:getCommandCenters() == 0 then
		return true
	end
	local usableComCenters = self:getUsableAbstractRadarElemtentsOfTable(self:getCommandCenters())
	return (#usableComCenters > 0)
end

function SkynetIADS:getCommandCenters()
	return self.commandCenters
end


function SkynetIADS.evaluateContacts(self)

	local ewRadars = self:getUsableEarlyWarningRadars()
	local samSites = self:getUsableSAMSites()
	
	--will add SAM Sites acting as EW Rardars to the ewRadars array:
	for i = 1, #samSites do
		local samSite = samSites[i]
		--We inform SAM sites that a target update is about to happen. If they have no targets in range after the cycle they go dark
		samSite:targetCycleUpdateStart()
		if samSite:getActAsEW() then
			table.insert(ewRadars, samSite)
		end
		--if the sam site is not in ew mode and active we grab the detected targets right here
		if samSite:isActive() and samSite:getActAsEW() == false then
			samSite:syncExternalJammerROE()
			local contacts = samSite:getDetectedTargets()
			for j = 1, #contacts do
				local contact = contacts[j]
				self:mergeContact(contact)
			end
		end
	end

	local samSitesToTrigger = {}
	
	for i = 1, #ewRadars do
		local ewRadar = ewRadars[i]
		--call go live in case ewRadar had to shut down (HARM attack) or restore ROE after SOMON lease expiry
		ewRadar:goLive()
		-- if an awacs has traveled more than a predeterminded distance we update the autonomous state of the SAMs
		if getmetatable(ewRadar) == SkynetIADSAWACSRadar and ewRadar:isUpdateOfAutonomousStateOfSAMSitesRequired() then
			self:buildRadarCoverageForEarlyWarningRadar(ewRadar)
		end
		local ewContacts = ewRadar:getDetectedTargets()
		if #ewContacts > 0 then
			local samSitesUnderCoverage = ewRadar:getUsableChildRadars()
			for j = 1, #samSitesUnderCoverage do
				local samSiteUnterCoverage = samSitesUnderCoverage[j]
				-- only if a SAM site is not active we add it to the hash of SAM sites to be iterated later on
				if samSiteUnterCoverage:isActive() == false then
					--we add them to a hash to make sure each SAM site is in the collection only once, reducing the number of loops we conduct later on
					samSitesToTrigger[samSiteUnterCoverage:getDCSName()] = samSiteUnterCoverage
				end
			end
			for j = 1, #ewContacts do
				local contact = ewContacts[j]
				self:mergeContact(contact)
			end
		end
	end

	self:cleanAgedTargets()

	-- Cache per-tick contact desc/category/position/heading across all dark SAM checks and HARM evaluation
	for i = 1, #self.contacts do
		local contact = self.contacts[i]
		if contact.beginTickCache then
			contact:beginTickCache()
		end
	end
	
	for samName, samToTrigger in pairs(samSitesToTrigger) do
		for j = 1, #self.contacts do
			local contact = self.contacts[j]
			-- Check Object.Category.WEAPON before Unit.Category filters so Weapon.Category.BOMB (3)
			-- does not collide with Unit.Category.SHIP (3) (walder#107: GBU-39, GBU-53/B, JDAM).
			if contact.isWeapon and contact:isWeapon() then
				samToTrigger:informOfContact(contact)
			else
				local description = contact:getDesc()
				local category = description.category
				if category and category ~= Unit.Category.GROUND_UNIT and category ~= Unit.Category.SHIP and category ~= Unit.Category.STRUCTURE then
					samToTrigger:informOfContact(contact)
				end
			end
		end
	end
	
	for i = 1, #samSites do
		local samSite = samSites[i]
		samSite:targetCycleUpdateEnd()
	end
	
	self.harmDetection:setContacts(self:getContacts())
	self.harmDetection:evaluateContacts()
	
	self.logger:printSystemStatus()

	for i = 1, #self.contacts do
		local contact = self.contacts[i]
		if contact.endTickCache then
			contact:endTickCache()
		end
	end
end

function SkynetIADS:rebuildContactsIndex()
	if type(self.contacts) ~= "table" then
		self.contacts = {}
	end
	local byName = {}
	local indexByName = {}
	for i, c in pairs(self.contacts) do
		if type(i) == "number" and c and c.getName then
			local cName = c:getName()
			if cName ~= nil then
				byName[cName] = c
				indexByName[cName] = i
			end
		end
	end
	local len = #self.contacts
	self.contactsByName = byName
	self.contactsIndexByName = indexByName
	self.contactsIndexRef = self.contacts
	self.contactsIndexedLen = len
	self.contactsFirstRef = len > 0 and self.contacts[1] or nil
	self.contactsLastRef = len > 0 and self.contacts[len] or nil
end

function SkynetIADS:ensureContactsIndex()
	if type(self.contacts) ~= "table" then
		self.contacts = {}
	end
	local len = #self.contacts
	local firstRef = len > 0 and self.contacts[1] or nil
	local lastRef = len > 0 and self.contacts[len] or nil
	if self.contactsByName == nil
		or self.contactsIndexByName == nil
		or self.contactsIndexRef ~= self.contacts
		or self.contactsIndexedLen ~= len
		or self.contactsFirstRef ~= firstRef
		or self.contactsLastRef ~= lastRef then
		self:rebuildContactsIndex()
	end
end

function SkynetIADS:cleanAgedTargets()
	local contactsToKeep = {}
	local contactsByNameToKeep = {}
	local contactsIndexByNameToKeep = {}
	for i = 1, #self.contacts do
		local contact = self.contacts[i]
		if contact and contact:getAge() < self.maxTargetAge then
			table.insert(contactsToKeep, contact)
			local idx = #contactsToKeep
			local contactName = contact.getName and contact:getName() or nil
			if contactName ~= nil then
				contactsByNameToKeep[contactName] = contact
				contactsIndexByNameToKeep[contactName] = idx
			end
		end
	end
	local newLen = #contactsToKeep
	self.contacts = contactsToKeep
	self.contactsByName = contactsByNameToKeep
	self.contactsIndexByName = contactsIndexByNameToKeep
	self.contactsIndexRef = self.contacts
	self.contactsIndexedLen = newLen
	self.contactsFirstRef = newLen > 0 and self.contacts[1] or nil
	self.contactsLastRef = newLen > 0 and self.contacts[newLen] or nil
end

--TODO unit test this method:
function SkynetIADS:getAbstracRadarElements()
	local abstractRadarElements = {}
	local ewRadars = self:getEarlyWarningRadars()
	local samSites = self:getSAMSites()
	
	for i = 1, #ewRadars do
		local ewRadar = ewRadars[i]
		table.insert(abstractRadarElements, ewRadar)
	end
	
	for i = 1, #samSites do
		local samSite = samSites[i]
		table.insert(abstractRadarElements, samSite)
	end
	return abstractRadarElements
end


function SkynetIADS:addRadarsToCommandCenters()

	--we clear any existing radars that may have been added earlier
	local comCenters = self:getCommandCenters()
	for i = 1, #comCenters do
		local comCenter = comCenters[i]
		comCenter:clearChildRadars()
	end	
	
	-- then we add child radars to the command centers
	local abstractRadarElements = self:getAbstracRadarElements()
		for i = 1, #abstractRadarElements do
			local abstractRadar = abstractRadarElements[i]
			self:addSingleRadarToCommandCenters(abstractRadar)
		end
end

function SkynetIADS:addSingleRadarToCommandCenters(abstractRadarElement)
	local comCenters = self:getCommandCenters()
	for i = 1, #comCenters do
		local comCenter = comCenters[i]
		comCenter:addChildRadar(abstractRadarElement)
	end	
end

-- this method rebuilds the radar coverage of the IADS, a complete rebuild is only required the first time the IADS is activated
-- during runtime it is sufficient to call buildRadarCoverageForSAMSite or buildRadarCoverageForEarlyWarningRadar method that just updates the IADS for one unit, this saves script execution time
function SkynetIADS:buildRadarCoverage()	
	
	--to build the basic radar coverage we use all SAM sites. Checks if SAM site has power or a connection node is done when using the SAM site later on
	local samSites = self:getSAMSites()
	
	--first we clear all child and parent radars that may have been added previously
	for i = 1, #samSites do
		local samSite = samSites[i]
		samSite:clearChildRadars()
		samSite:clearParentRadars()
	end
	
	local ewRadars = self:getEarlyWarningRadars()
	
	for i = 1, #ewRadars do
		local ewRadar = ewRadars[i]
		ewRadar:clearChildRadars()
	end	
	
	--then we rebuild the radar coverage
	local abstractRadarElements = self:getAbstracRadarElements()
	for i = 1, #abstractRadarElements do
		local abstract = abstractRadarElements[i]
		self:buildRadarCoverageForAbstractRadarElement(abstract)
	end
	
	self:addRadarsToCommandCenters()
	
	--we call this once on all sam sites, to make sure autonomous sites go live when IADS activates
	for i = 1, #samSites do
		local samSite = samSites[i]
		samSite:informChildrenOfStateChange()
	end

end

function SkynetIADS:buildRadarCoverageForAbstractRadarElement(abstractRadarElement)
	local abstractRadarElements = self:getAbstracRadarElements()
	for i = 1, #abstractRadarElements do
		local aElementToCompare = abstractRadarElements[i]
		if aElementToCompare ~= abstractRadarElement then
			if abstractRadarElement:isInRadarDetectionRangeOf(aElementToCompare) then
				self:buildRadarAssociation(aElementToCompare, abstractRadarElement)
			end
			if aElementToCompare:isInRadarDetectionRangeOf(abstractRadarElement) then
				self:buildRadarAssociation(abstractRadarElement, aElementToCompare)
			end
		end
	end
end

function SkynetIADS:buildRadarAssociation(parent, child)
	--chilren should only be SAM sites not EW radars
	if ( getmetatable(child) == SkynetIADSSamSite ) then
		parent:addChildRadar(child)
	end
	--Only SAM Sites should have parent Radars, not EW Radars
	if ( getmetatable(child) == SkynetIADSSamSite ) then
		child:addParentRadar(parent)
	end
end

function SkynetIADS:buildRadarCoverageForSAMSite(samSite)
	self:buildRadarCoverageForAbstractRadarElement(samSite)
	self:addSingleRadarToCommandCenters(samSite)
end

function SkynetIADS:buildRadarCoverageForEarlyWarningRadar(ewRadar)
	self:buildRadarCoverageForAbstractRadarElement(ewRadar)
	self:addSingleRadarToCommandCenters(ewRadar)
end

function SkynetIADS:mergeContact(contact)
	self:ensureContactsIndex()
	local contactName = contact and contact.getName and contact:getName() or nil
	local iadsContact = nil
	if contactName ~= nil then
		local idx = self.contactsIndexByName[contactName]
		local candidate = self.contactsByName[contactName]
		if candidate ~= nil then
			if idx ~= nil and self.contacts[idx] == candidate then
				iadsContact = candidate
			else
				self:rebuildContactsIndex()
				idx = self.contactsIndexByName[contactName]
				candidate = self.contactsByName[contactName]
				if candidate ~= nil and idx ~= nil and self.contacts[idx] == candidate then
					iadsContact = candidate
				end
			end
		end
	end
	if iadsContact ~= nil then
		iadsContact:refresh()
		--these contacts are used in the logger we set a kown harm state of a contact coming from a SAM site. So the logger will show them als HARMs
		contact:setHARMState(iadsContact:getHARMState())
		local radars = contact:getAbstractRadarElementsDetected()
		for j = 1, #radars do
			local radar = radars[j]
			iadsContact:addAbstractRadarElementDetected(radar)
		end
	else
		local insertIdx = #self.contacts + 1
		self.contacts[insertIdx] = contact
		local newLen = #self.contacts
		if contactName ~= nil then
			self.contactsByName[contactName] = contact
			self.contactsIndexByName[contactName] = insertIdx
		end
		self.contactsIndexedLen = newLen
		self.contactsFirstRef = newLen > 0 and self.contacts[1] or nil
		self.contactsLastRef = newLen > 0 and self.contacts[newLen] or nil
	end
end


function SkynetIADS:getContacts()
	return self.contacts
end

function SkynetIADS:getDebugSettings()
	return self.logger.debugOutput
end

function SkynetIADS:printOutput(output, typeWarning)
	self.logger:printOutput(output, typeWarning)
end

function SkynetIADS:printOutputToLog(output)
	self.logger:printOutputToLog(output)
end

-- will start going through the Early Warning Radars and SAM sites to check what targets they have detected
function SkynetIADS.activate(self)
	mist.removeFunction(self.ewRadarScanMistTaskID)
	local startTime = self:getEvaluateContactsStartTime()
	self.ewRadarScanMistTaskID = mist.scheduleFunction(SkynetIADS.evaluateContacts, {self}, startTime, self.contactUpdateInterval)
	self:buildRadarCoverage()
end

function SkynetIADS:setupSAMSitesAndThenActivate(setupTime)
	self:activate()
	self.logger:printOutputToLog("DEPRECATED: setupSAMSitesAndThenActivate, no longer needed since using enableEmission instead of AI on / off allows for the Ground units to setup with their radars turned off")
end

function SkynetIADS:deactivate()
	self.eventHandlerActive = false
	world.removeEventHandler(self)
	mist.removeFunction(self.ewRadarScanMistTaskID)
	mist.removeFunction(self.samSetupMistTaskID)
	self:deativateSAMSites()
	self:deactivateEarlyWarningRadars()
	self:deactivateCommandCenters()
	self.launcherByUnitName = {}
	self.launcherByUnitId = {}
	self.deadSubscribersByName = {}
	self.deadSubscribersById = {}
	self.elementsByGroupName = {}
end

function SkynetIADS:deactivateCommandCenters()
	for i = 1, #self.commandCenters do
		local comCenter = self.commandCenters[i]
		comCenter:cleanUp()
	end
end

function SkynetIADS:deativateSAMSites()
	for i = 1, #self.samSites do
		local samSite = self.samSites[i]
		samSite:cleanUp()
	end
end

function SkynetIADS:deactivateEarlyWarningRadars()
	for i = 1, #self.earlyWarningRadars do
		local ewRadar = self.earlyWarningRadars[i]
		ewRadar:cleanUp()
	end
end	

function SkynetIADS:addRadioMenu()
	self.radioMenu = missionCommands.addSubMenu('SKYNET IADS '..self:getCoalitionString())
	local displayIADSStatus = missionCommands.addCommand('show IADS Status', self.radioMenu, SkynetIADS.updateDisplay, {self = self, value = true, option = 'IADSStatus'})
	local displayIADSStatus = missionCommands.addCommand('hide IADS Status', self.radioMenu, SkynetIADS.updateDisplay, {self = self, value = false, option = 'IADSStatus'})
	local displayIADSStatus = missionCommands.addCommand('show contacts', self.radioMenu, SkynetIADS.updateDisplay, {self = self, value = true, option = 'contacts'})
	local displayIADSStatus = missionCommands.addCommand('hide contacts', self.radioMenu, SkynetIADS.updateDisplay, {self = self, value = false, option = 'contacts'})
end

function SkynetIADS:removeRadioMenu()
	missionCommands.removeItem(self.radioMenu)
end

function SkynetIADS.updateDisplay(params)
	local option = params.option
	local self = params.self
	local value = params.value
	if option == 'IADSStatus' then
		self:getDebugSettings()[option] = value
	elseif option == 'contacts' then
		self:getDebugSettings()[option] = value
	end
end

function SkynetIADS:getCoalitionString()
	local coalitionStr = "RED"
	if self.coalitionID == coalition.side.BLUE then
		coalitionStr = "BLUE"
	elseif self.coalitionID == coalition.side.NEUTRAL then
		coalitionStr = "NEUTRAL"
	end
		
	if self.name then
		coalitionStr = "COALITION: "..coalitionStr.." | NAME: "..self.name
	end
	
	return coalitionStr
end

function SkynetIADS:getMooseConnector()
	if self.mooseConnector == nil then
		self.mooseConnector = SkynetMooseA2ADispatcherConnector:create(self)
	end
	return self.mooseConnector
end

function SkynetIADS:addMooseSetGroup(mooseSetGroup)
	self:getMooseConnector():addMooseSetGroup(mooseSetGroup)
end

end

do

SkynetMooseA2ADispatcherConnector = {}

function SkynetMooseA2ADispatcherConnector:create(iads)
	local instance = {}
	setmetatable(instance, self)
	self.__index = self
	instance.iadsCollection = {}
	instance.mooseGroups = {}
	instance.ewRadarGroupNames = {}
	instance.samSiteGroupNames = {}
	table.insert(instance.iadsCollection, iads)
	return instance
end

function SkynetMooseA2ADispatcherConnector:addIADS(iads)
	table.insert(self.iadsCollection, iads)
end

function SkynetMooseA2ADispatcherConnector:addMooseSetGroup(mooseSetGroup)
	table.insert(self.mooseGroups, mooseSetGroup)
	self:update()
end

function SkynetMooseA2ADispatcherConnector:getEarlyWarningRadarGroupNames()
	self.ewRadarGroupNames = {}
	for i = 1, #self.iadsCollection do
		local ewRadars = self.iadsCollection[i]:getUsableEarlyWarningRadars()
		for j = 1, #ewRadars do
			local ewRadar = ewRadars[j]
			table.insert(self.ewRadarGroupNames, ewRadar:getDCSRepresentation():getGroup():getName())
		end
	end
	return self.ewRadarGroupNames
end

function SkynetMooseA2ADispatcherConnector:getSAMSiteGroupNames()
	self.samSiteGroupNames = {}
	for i = 1, #self.iadsCollection do
		local samSites = self.iadsCollection[i]:getUsableSAMSites()
		for j = 1, #samSites do
			local samSite = samSites[j]
			table.insert(self.samSiteGroupNames, samSite:getDCSName())
		end
	end
	return self.samSiteGroupNames
end

function SkynetMooseA2ADispatcherConnector:update()
	
	--mooseGroup elements are type of:
	--https://flightcontrol-master.github.io/MOOSE_DOCS_DEVELOP/Documentation/Core.Set.html##(SET_GROUP)
	
	--remove previously set group names:
	for i = 1, #self.mooseGroups do
		local mooseGroup = self.mooseGroups[i]
		mooseGroup:RemoveGroupsByName(self.ewRadarGroupNames)
		mooseGroup:RemoveGroupsByName(self.samSiteGroupNames)
	end
	
	--add group names of IADS radars that are currently usable by the IADS:
	for i = 1, #self.mooseGroups do
		local mooseGroup = self.mooseGroups[i]
		mooseGroup:AddGroupsByName(self:getEarlyWarningRadarGroupNames())
		mooseGroup:AddGroupsByName(self:getSAMSiteGroupNames())
	end
end

end

do


SkynetIADSTableDelegator = {}

function SkynetIADSTableDelegator:create()
	local instance = {}
	local forwarder = {}
	forwarder.__index = function(tbl, name)
		tbl[name] = function(self, ...)
				for i = 1, #self do
					self[i][name](self[i], ...)
				end
				return self
			end
		return tbl[name]
	end
	setmetatable(instance, forwarder)
	instance.__index = forwarder
	return instance
end

end

do

SkynetIADSAbstractDCSObjectWrapper = {}

function SkynetIADSAbstractDCSObjectWrapper:create(dcsRepresentation)
	local instance = {}
	setmetatable(instance, self)
	self.__index = self
	instance.dcsName = ""
	instance.typeName = ""
	instance:setDCSRepresentation(dcsRepresentation)
	if getmetatable(dcsRepresentation) ~= Group then
		instance.typeName = dcsRepresentation:getTypeName()
	end
	return instance
end

function SkynetIADSAbstractDCSObjectWrapper:setDCSRepresentation(representation)
	self.dcsRepresentation = representation
	if self.dcsRepresentation then
		self.dcsName = self.dcsRepresentation:getName()
		if (self.dcsName == nil or string.len(self.dcsName) == 0) and self.dcsRepresentation.id_ then
			self.dcsName = self.dcsRepresentation.id_
		end
	end
end

function SkynetIADSAbstractDCSObjectWrapper:getDCSRepresentation()
	return self.dcsRepresentation
end

function SkynetIADSAbstractDCSObjectWrapper:getName()
	return self.dcsName
end

function SkynetIADSAbstractDCSObjectWrapper:getTypeName()
	return self.typeName
end

function SkynetIADSAbstractDCSObjectWrapper:getPosition()
	return self.dcsRepresentation:getPosition()
end

function SkynetIADSAbstractDCSObjectWrapper:isExist()
	if self.dcsRepresentation then
		return self.dcsRepresentation:isExist()
	else
		return false
	end
end

function SkynetIADSAbstractDCSObjectWrapper:insertToTableIfNotAlreadyAdded(tbl, object)
	local isAdded = false
	for i = 1, #tbl do
		local child = tbl[i]
		if child == object then
			isAdded = true
		end
	end
	if isAdded == false then
		table.insert(tbl, object)
	end
	return not isAdded
end

-- helper code for class inheritance
function inheritsFrom( baseClass )

    local new_class = {}
    local class_mt = { __index = new_class }

    function new_class:create()
        local newinst = {}
        setmetatable( newinst, class_mt )
        return newinst
    end

    if nil ~= baseClass then
        setmetatable( new_class, { __index = baseClass } )
    end

    -- Implementation of additional OO properties starts here --

    -- Return the class object of the instance
    function new_class:class()
        return new_class
    end

    -- Return the super class object of the instance
    function new_class:superClass()
        return baseClass
    end

    -- Return true if the caller is an instance of theClass
    function new_class:isa( theClass )
        local b_isa = false

        local cur_class = new_class

        while ( nil ~= cur_class ) and ( false == b_isa ) do
            if cur_class == theClass then
                b_isa = true
            else
                cur_class = cur_class:superClass()
            end
        end

        return b_isa
    end

    return new_class
end


end


do

SkynetIADSAbstractElement = {}
SkynetIADSAbstractElement = inheritsFrom(SkynetIADSAbstractDCSObjectWrapper)

function SkynetIADSAbstractElement:create(dcsRepresentation, iads)
	local instance = self:superClass():create(dcsRepresentation)
	setmetatable(instance, self)
	self.__index = self
	instance.connectionNodes = {}
	instance.powerSources = {}
	instance.iads = iads
	instance.natoName = "UNKNOWN"
	instance.groupName = instance.dcsName
	if dcsRepresentation ~= nil then
		if getmetatable(dcsRepresentation) == Group then
			instance.groupName = dcsRepresentation:getName()
		elseif dcsRepresentation.getGroup then
			local ok, grp = pcall(function() return dcsRepresentation:getGroup() end)
			if ok and grp and grp.isExist and grp:isExist() and grp.getName then
				instance.groupName = grp:getName()
			end
		end
	end
	if iads and iads.registerDeadSubscriber then
		iads:registerDeadSubscriber(dcsRepresentation, instance)
	end
	return instance
end

function SkynetIADSAbstractElement:getGroupName()
	if self.groupName ~= nil and self.groupName ~= "" then
		return self.groupName
	end
	local dcsRep = self:getDCSRepresentation()
	if dcsRep ~= nil and self:isExist() then
		if getmetatable(dcsRep) == Group then
			self.groupName = dcsRep:getName()
		elseif dcsRep.getGroup then
			local ok, grp = pcall(function() return dcsRep:getGroup() end)
			if ok and grp and grp.isExist and grp:isExist() and grp.getName then
				self.groupName = grp:getName()
			end
		end
	end
	return self.groupName or self.dcsName
end

function SkynetIADSAbstractElement:removeEventHandlers()
	if self.iads and self.iads.unregisterElement then
		self.iads:unregisterElement(self)
	end
end

function SkynetIADSAbstractElement:cleanUp()
	self:removeEventHandlers()
end

function SkynetIADSAbstractElement:isDestroyed()
	return self:getDCSRepresentation():isExist() == false
end

function SkynetIADSAbstractElement:addPowerSource(powerSource)
	table.insert(self.powerSources, powerSource)
	if self.iads and self.iads.registerDeadSubscriber then
		self.iads:registerDeadSubscriber(powerSource, self)
	end
	self:informChildrenOfStateChange()
	return self
end

function SkynetIADSAbstractElement:getPowerSources()
	return self.powerSources
end

function SkynetIADSAbstractElement:addConnectionNode(connectionNode)
	table.insert(self.connectionNodes, connectionNode)
	if self.iads and self.iads.registerDeadSubscriber then
		self.iads:registerDeadSubscriber(connectionNode, self)
	end
	self:informChildrenOfStateChange()
	return self
end

function SkynetIADSAbstractElement:getConnectionNodes()
	return self.connectionNodes
end

function SkynetIADSAbstractElement:hasActiveConnectionNode()
	local connectionNode = self:genericCheckOneObjectIsAlive(self.connectionNodes)
	if connectionNode == false and self.iads:getDebugSettings().samNoConnection then
		self.iads:printOutput(self:getDescription().." no connection to Command Center")
	end
	return connectionNode
end

function SkynetIADSAbstractElement:hasWorkingPowerSource()
	local power = self:genericCheckOneObjectIsAlive(self.powerSources)
	if power == false and self.iads:getDebugSettings().hasNoPower then
		self.iads:printOutput(self:getDescription().." has no power")
	end
	return power
end

function SkynetIADSAbstractElement:getDCSName()
	return self.dcsName
end

-- generic function to theck if power plants, command centers, connection nodes are still alive
function SkynetIADSAbstractElement:genericCheckOneObjectIsAlive(objects)
	local isAlive = (#objects == 0)
	for i = 1, #objects do
		local object = objects[i]
		--if we find one object that is not fully destroyed we assume the IADS is still working
		if object:isExist() then
			isAlive = true
			break
		end
	end
	return isAlive
end

function SkynetIADSAbstractElement:getNatoName()
	return self.natoName
end

function SkynetIADSAbstractElement:getDescription()
	return "IADS ELEMENT: "..self:getDCSName().." | Type: "..tostring(self:getNatoName())
end

function SkynetIADSAbstractElement:onEvent(event)
	--if a unit is destroyed we check to see if its a power plant powering the unit or a connection node
	if event.id == world.event.S_EVENT_DEAD then
		local destroyed = self:isDestroyed()
		if self:hasWorkingPowerSource() == false or destroyed then
			self:goDark()
			self:informChildrenOfStateChange()
			if self.syncDarkGroupState then
				self:syncDarkGroupState()
			end
		end
		if self:hasActiveConnectionNode() == false then
			self:informChildrenOfStateChange()
		end
	end
	if event.id == world.event.S_EVENT_SHOT then
		self:weaponFired(event)
	end
	local shootingEndId = (world and world.event and world.event.S_EVENT_SHOOTING_END) or 24
	if event.id == shootingEndId then
		self:onLauncherShootingEnd(event)
	end
end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:weaponFired(event)
	
end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:onLauncherShootingEnd(event, launcher)
	
end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:goDark()
	
end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:goAutonomous()

end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:setToCorrectAutonomousState()

end

--placeholder method, can be implemented by subclasses
function SkynetIADSAbstractElement:informChildrenOfStateChange()
	
end

end

do

_G.SkynetDarkGroups = _G.SkynetDarkGroups or {}

SkynetIADSAbstractRadarElement = {}
SkynetIADSAbstractRadarElement = inheritsFrom(SkynetIADSAbstractElement)

SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI = 1
SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK = 2

SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE = 1
SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE = 2

SkynetIADSAbstractRadarElement.HARM_TO_SAM_ASPECT = 15
SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_NM = 20
SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_TTI_SECONDS = 75
SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_MAX_NM = 65

SkynetIADSAbstractRadarElement.MUNITION_TO_SAM_ASPECT = 25
SkynetIADSAbstractRadarElement.PD_WAKE_RANGE_MULTIPLIER = 1.4
SkynetIADSAbstractRadarElement.PD_WAKE_LEAD_SECONDS = 10
SkynetIADSAbstractRadarElement.PD_WAKE_MAX_LEAD_METERS = 15000
SkynetIADSAbstractRadarElement.PD_FALLBACK_RANGE_METERS = 3000
SkynetIADSAbstractRadarElement.SHELLS_PER_ENGAGEMENT = 30

-- Active-radar SAM midcourse datalink hold before allowing shoot-and-blink dark transition
SkynetIADSAbstractRadarElement.ACTIVE_RADAR_MIDCOURSE_HOLD_SECONDS = 12
SkynetIADSAbstractRadarElement.HARM_SCAN_INTERVAL_SECONDS = 2

-- Guarded DCS 2.9 Ground & Naval AI option IDs/values (never pass Air WEAPON_FREE to ground/naval!)
SkynetIADSAbstractRadarElement.GROUND_OPT_ROE = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.id and AI.Option.Ground.id.ROE) or 0
SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_OPEN_FIRE = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.val and AI.Option.Ground.val.ROE and AI.Option.Ground.val.ROE.OPEN_FIRE) or 2
SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_WEAPON_HOLD = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.val and AI.Option.Ground.val.ROE and AI.Option.Ground.val.ROE.WEAPON_HOLD) or 4
SkynetIADSAbstractRadarElement.GROUND_OPT_ALARM_STATE = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.id and AI.Option.Ground.id.ALARM_STATE) or 9
SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_GREEN = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.val and AI.Option.Ground.val.ALARM_STATE and AI.Option.Ground.val.ALARM_STATE.GREEN) or 1
SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_RED = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.val and AI.Option.Ground.val.ALARM_STATE and AI.Option.Ground.val.ALARM_STATE.RED) or 2
SkynetIADSAbstractRadarElement.GROUND_OPT_ENGAGE_AIR_WEAPONS = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.id and AI.Option.Ground.id.ENGAGE_AIR_WEAPONS) or 20
SkynetIADSAbstractRadarElement.GROUND_OPT_EVASION_OF_ARM = (AI and AI.Option and AI.Option.Ground and AI.Option.Ground.id and AI.Option.Ground.id.EVASION_OF_ARM) or 31

SkynetIADSAbstractRadarElement.NAVAL_OPT_ROE = (AI and AI.Option and AI.Option.Naval and AI.Option.Naval.id and AI.Option.Naval.id.ROE) or 0
SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_OPEN_FIRE = (AI and AI.Option and AI.Option.Naval and AI.Option.Naval.val and AI.Option.Naval.val.ROE and AI.Option.Naval.val.ROE.OPEN_FIRE) or 2
SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_WEAPON_HOLD = (AI and AI.Option and AI.Option.Naval and AI.Option.Naval.val and AI.Option.Naval.val.ROE and AI.Option.Naval.val.ROE.WEAPON_HOLD) or 4

function SkynetIADSAbstractRadarElement.normalizeBoolean(val)
	if val == true or val == false then
		return val
	end
	if type(val) == "string" then
		local s = string.lower(val:match("^%s*(.-)%s*$") or "")
		if s == "true" or s == "1" or s == "yes" then
			return true
		elseif s == "false" or s == "0" or s == "no" then
			return false
		end
	end
	return nil
end

function SkynetIADSAbstractRadarElement.normalizeEngagementZone(val)
	if val == SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE
		or val == SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE then
		return val
	end
	if type(val) == "string" then
		local s = val:match("^%s*(.-)%s*$") or ""
		local num = tonumber(s)
		if num == SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE
			or num == SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE then
			return num
		end
		local token = string.upper(s)
		token = token:gsub("^SKYNETIADSABSTRACTRADARELEMENT%.", "")
		if token == "GO_LIVE_WHEN_IN_KILL_ZONE" then
			return SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE
		elseif token == "GO_LIVE_WHEN_IN_SEARCH_RANGE" then
			return SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE
		end
	end
	return nil
end

function SkynetIADSAbstractRadarElement.normalizeAutonomousBehaviour(val)
	if val == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI
		or val == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK then
		return val
	end
	if type(val) == "string" then
		local s = val:match("^%s*(.-)%s*$") or ""
		local num = tonumber(s)
		if num == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI
			or num == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK then
			return num
		end
		local token = string.upper(s)
		token = token:gsub("^SKYNETIADSABSTRACTRADARELEMENT%.", "")
		if token == "AUTONOMOUS_STATE_DCS_AI" then
			return SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI
		elseif token == "AUTONOMOUS_STATE_DARK" then
			return SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK
		end
	end
	return nil
end

function SkynetIADSAbstractRadarElement:create(dcsElementWithRadar, iads)
	local instance = self:superClass():create(dcsElementWithRadar, iads)
	setmetatable(instance, self)
	self.__index = self
	instance.aiState = false
	instance.harmScanID = nil
	instance.harmSilenceID = nil
	instance.lastJammerUpdate = 0
	instance.objectsIdentifiedAsHarms = {}
	instance.objectsIdentifiedAsIncomingMunitions = {}
	instance.objectsIdentifiedAsHarmsMaxTargetAge = 60
	instance.launchers = {}
	instance.trackingRadars = {}
	instance.searchRadars = {}
	instance.parentRadars = {}
	instance.childRadars = {}
	instance.missilesInFlight = {}
	instance.missileHoldUntil = {}
	instance.activeRadarMidcourseHoldSeconds = SkynetIADSAbstractRadarElement.ACTIVE_RADAR_MIDCOURSE_HOLD_SECONDS
	instance.pointDefences = {}
	instance.harmDecoys = {}
	instance.autonomousBehaviour = SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI
	instance.goLiveRange = SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE
	instance.isAutonomous = true
	instance.harmDetectionChance = 0
	instance.minHarmShutdownTime = 0
	instance.maxHarmShutDownTime = 0
	instance.minHarmPresetShutdownTime = 30
	instance.maxHarmPresetShutdownTime = 180
	instance.harmShutdownTime = 0
	instance.firingRangePercent = 100
	instance.actAsEW = false
	instance.cachedTargets = {}
	instance.cachedTargetsMaxAge = 1
	instance.cachedTargetsCurrentAge = 0
	instance.goLiveTime = 0
	instance.engageAirWeapons = false
	instance.isAPointDefence = false
	instance.canEngageHARM = false
	instance.dataBaseSupportedTypesCanEngageHARM = false
	instance.dataBaseSupportedTypesCanFireOnMarch = false
	instance.armCapacityPerLauncher = 1
	instance.shellsPerEngagement = SkynetIADSAbstractRadarElement.SHELLS_PER_ENGAGEMENT
	instance.useLegacyAIOnOffForStationaryHARM = nil
	instance.roeDeferredByExternalJam = false
	instance.elementCategory = nil
	-- 5 seconds seems to be a good value for the sam site to find the target with its organic radar
	instance.noCacheActiveForSecondsAfterGoLive = 5
	instance:getElementCategory()
	return instance
end

function SkynetIADSAbstractRadarElement:getElementCategory()
	if self.elementCategory ~= nil then
		return self.elementCategory
	end
	local dcsRep = self:getDCSRepresentation()
	if dcsRep == nil or (dcsRep.isExist and not dcsRep:isExist()) then
		return "GROUND"
	end
	local shipGroupCat = (Group and Group.Category and Group.Category.SHIP) or 3
	local airGroupCat = (Group and Group.Category and Group.Category.AIRPLANE) or 0
	local heloGroupCat = (Group and Group.Category and Group.Category.HELICOPTER) or 1
	local groundGroupCat = (Group and Group.Category and Group.Category.GROUND) or 2

	local shipUnitCat = (Unit and Unit.Category and Unit.Category.SHIP) or 3
	local airUnitCat = (Unit and Unit.Category and Unit.Category.AIRPLANE) or 0
	local heloUnitCat = (Unit and Unit.Category and Unit.Category.HELICOPTER) or 1

	if getmetatable(dcsRep) == Group then
		if dcsRep.getCategory then
			local ok, gCat = pcall(function() return dcsRep:getCategory() end)
			if ok and gCat ~= nil then
				if gCat == shipGroupCat then
					self.elementCategory = "SHIP"
					return self.elementCategory
				elseif gCat == airGroupCat or gCat == heloGroupCat then
					self.elementCategory = "AIR"
					return self.elementCategory
				elseif gCat == groundGroupCat then
					self.elementCategory = "GROUND"
					return self.elementCategory
				end
			end
		end
		if dcsRep.getUnits then
			local units = dcsRep:getUnits()
			if units and units[1] and units[1].getDesc then
				local ok, desc = pcall(function() return units[1]:getDesc() end)
				local uCat = ok and desc and desc.category or nil
				if uCat == shipUnitCat then
					self.elementCategory = "SHIP"
					return self.elementCategory
				elseif uCat == airUnitCat or uCat == heloUnitCat then
					self.elementCategory = "AIR"
					return self.elementCategory
				end
			end
		end
		self.elementCategory = "GROUND"
		return self.elementCategory
	end

	if dcsRep.getDesc then
		local ok, desc = pcall(function() return dcsRep:getDesc() end)
		local uCat = ok and desc and desc.category or nil
		if uCat == shipUnitCat then
			self.elementCategory = "SHIP"
			return self.elementCategory
		elseif uCat == airUnitCat or uCat == heloUnitCat then
			self.elementCategory = "AIR"
			return self.elementCategory
		end
	end
	self.elementCategory = "GROUND"
	return self.elementCategory
end

function SkynetIADSAbstractRadarElement:isNavalUnit()
	return self:getElementCategory() == "SHIP"
end

function SkynetIADSAbstractRadarElement:isAirUnit()
	return self:getElementCategory() == "AIR"
end

function SkynetIADSAbstractRadarElement:isGroundUnit()
	return self:getElementCategory() == "GROUND"
end

function SkynetIADSAbstractRadarElement:isRelocating()
	return false
end

function SkynetIADSAbstractRadarElement:isAutonomousDark()
	return self:getAutonomousState() == true
		and self:getAutonomousBehaviour() == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK
end

function SkynetIADSAbstractRadarElement:getGroupController()
	if self:isDestroyed() then
		return nil
	end
	local dcsRep = self:getDCSRepresentation()
	if dcsRep == nil or not dcsRep:isExist() then
		return nil
	end
	if getmetatable(dcsRep) == Group then
		return dcsRep:getController()
	end
	if dcsRep.getGroup then
		local ok, grp = pcall(function() return dcsRep:getGroup() end)
		if ok and grp and grp.isExist and grp:isExist() and grp.getController then
			return grp:getController()
		end
	end
	return dcsRep:getController()
end

function SkynetIADSAbstractRadarElement:disableNativeEvasionOfARM()
	if not self:isGroundUnit() or self:isDestroyed() then
		return self
	end
	local cont = self:getGroupController()
	if cont then
		cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_EVASION_OF_ARM, false)
	end
	return self
end

function SkynetIADSAbstractRadarElement:setUseLegacyAIOnOffForStationaryHARM(state)
	if state == nil then
		self.useLegacyAIOnOffForStationaryHARM = nil
		return self
	end
	local normalized = SkynetIADSAbstractRadarElement.normalizeBoolean(state)
	if normalized ~= nil then
		self.useLegacyAIOnOffForStationaryHARM = normalized
	end
	return self
end

function SkynetIADSAbstractRadarElement:getUseLegacyAIOnOffForStationaryHARM()
	if self.useLegacyAIOnOffForStationaryHARM ~= nil then
		return self.useLegacyAIOnOffForStationaryHARM
	end
	if self.iads and self.iads.getUseLegacyAIOnOffForStationaryHARM then
		return self.iads:getUseLegacyAIOnOffForStationaryHARM() == true
	end
	return false
end

function SkynetIADSAbstractRadarElement:shouldUseLegacyAIOnOffForStationaryHARM()
	if not self:isGroundUnit() then
		return false
	end
	if self.getActMobile and self:getActMobile() == true then
		return false
	end
	return self:getUseLegacyAIOnOffForStationaryHARM() == true
end

function SkynetIADSAbstractRadarElement:setActiveRadarMidcourseHoldSeconds(seconds)
	if type(seconds) == "number" and seconds >= 0 then
		self.activeRadarMidcourseHoldSeconds = seconds
	end
	return self
end

function SkynetIADSAbstractRadarElement:getActiveRadarMidcourseHoldSeconds()
	return self.activeRadarMidcourseHoldSeconds or SkynetIADSAbstractRadarElement.ACTIVE_RADAR_MIDCOURSE_HOLD_SECONDS
end

function SkynetIADSAbstractRadarElement:isJammedByExternalEW()
	local tbl = _G and _G.JammedLaunchers
	if type(tbl) ~= "table" then
		return false
	end
	local groupName = self:getGroupName()
	if not groupName or groupName == "" then
		return false
	end
	local entry = tbl[groupName]
	if type(entry) == "table" and type(entry.untilT) == "number" then
		return entry.untilT > timer.getTime()
	end
	return false
end

function SkynetIADSAbstractRadarElement:syncExternalJammerROE()
	if self:isDestroyed() or self.aiState ~= true then
		return
	end
	if self:isJammedByExternalEW() then
		self.roeDeferredByExternalJam = true
		return
	end
	if self.roeDeferredByExternalJam == true and not self:isRelocating() then
		if self:isNavalUnit() then
			local cont = self:getGroupController()
			if cont then
				cont:setOption(SkynetIADSAbstractRadarElement.NAVAL_OPT_ROE, SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_OPEN_FIRE)
			end
		elseif self:isGroundUnit() then
			local cont = self:getController()
			if cont then
				cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ROE, SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_OPEN_FIRE)
			end
		end
		self.roeDeferredByExternalJam = false
	end
end

function SkynetIADSAbstractRadarElement:syncDarkGroupState()
	_G.SkynetDarkGroups = _G.SkynetDarkGroups or {}
	local groupName = self:getGroupName()
	if not groupName or groupName == "" then
		return
	end
	if self.iads and self.iads.isElementRegisteredInDarkGroupTracker and self.iads:isElementRegisteredInDarkGroupTracker(self, groupName) then
		self.iads:updateDarkGroupState(groupName)
		return
	end
	if self:isDestroyed() or self:isNavalUnit() then
		_G.SkynetDarkGroups[groupName] = nil
	elseif self:isActive() and self:hasWorkingPowerSource() then
		_G.SkynetDarkGroups[groupName] = nil
	else
		_G.SkynetDarkGroups[groupName] = true
	end
end

function SkynetIADSAbstractRadarElement:findMatchingLauncher(initiator)
	if initiator == nil then
		return nil
	end
	local initName = nil
	if initiator.getName then
		local ok, n = pcall(function() return initiator:getName() end)
		if ok then
			initName = n
		end
	end
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		local rep = launcher:getDCSRepresentation()
		if rep == initiator or (initName ~= nil and launcher:getName() == initName) then
			return launcher
		end
	end
	return nil
end

-- Guidance-aware shoot-and-blink:
--   IR-guided SAMs -> release radar hold immediately
--   Active-radar SAMs -> hold briefly for midcourse datalink support, then allow blink dark
--   SARH / TVM / command / unknown -> hold radar live until missile termination
function SkynetIADSAbstractRadarElement:weaponFired(event)
	if event.id == world.event.S_EVENT_SHOT then
		local weapon = event.weapon
		local launcherFired = event.initiator
		if weapon and launcherFired then
			local launcher = self:findMatchingLauncher(launcherFired)
			if launcher then
				if launcher.invalidateAmmoCache then
					launcher:invalidateAmmoCache()
				end
				local guidance = nil
				if weapon.getDesc then
					local ok, desc = pcall(function() return weapon:getDesc() end)
					if ok and desc then
						guidance = desc.guidance
					end
				end
				if Weapon and Weapon.GuidanceType and Weapon.GuidanceType.IR ~= nil and guidance == Weapon.GuidanceType.IR then
					-- IR-guided SAM: no radar illumination required, release immediately
					return
				elseif Weapon and Weapon.GuidanceType and Weapon.GuidanceType.RADAR_ACTIVE ~= nil and guidance == Weapon.GuidanceType.RADAR_ACTIVE then
					local holdSec = self:getActiveRadarMidcourseHoldSeconds()
					if holdSec > 0 then
						table.insert(self.missilesInFlight, weapon)
						self.missileHoldUntil[weapon] = timer.getTime() + holdSec
					end
				else
					table.insert(self.missilesInFlight, weapon)
					self.missileHoldUntil[weapon] = nil
				end
			end
		end
	end
end

function SkynetIADSAbstractRadarElement:onLauncherShootingEnd(event, matchedLauncher)
	local launcher = matchedLauncher
	if launcher == nil and event and event.initiator then
		launcher = self:findMatchingLauncher(event.initiator)
	end
	if launcher then
		if launcher.invalidateAmmoCache then
			launcher:invalidateAmmoCache()
		end
		self:goDarkIfOutOfAmmo()
	end
end

function SkynetIADSAbstractRadarElement:setCachedTargetsMaxAge(maxAge)
	self.cachedTargetsMaxAge = maxAge
end

function SkynetIADSAbstractRadarElement:cleanUp()
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		pointDefence:cleanUp()
	end
	mist.removeFunction(self.harmScanID)
	mist.removeFunction(self.harmSilenceID)
	--call method from super class
	self:removeEventHandlers()
end

function SkynetIADSAbstractRadarElement:setIsAPointDefence(state)
	local normalized = SkynetIADSAbstractRadarElement.normalizeBoolean(state)
	if normalized ~= nil then
		self.isAPointDefence = normalized
	end
end

function SkynetIADSAbstractRadarElement:getIsAPointDefence()
	return self.isAPointDefence
end

function SkynetIADSAbstractRadarElement:addPointDefence(pointDefence)
	if pointDefence then
		table.insert(self.pointDefences, pointDefence)
		pointDefence:setIsAPointDefence(true)
	end
	return self
end

function SkynetIADSAbstractRadarElement:getPointDefences()
	return self.pointDefences
end

function SkynetIADSAbstractRadarElement:addHARMDecoy(harmDecoy)
	table.insert(self.harmDecoys, harmDecoy)
end

function SkynetIADSAbstractRadarElement:addParentRadar(parentRadar)
	self:insertToTableIfNotAlreadyAdded(self.parentRadars, parentRadar)
	self:informChildrenOfStateChange()
end

function SkynetIADSAbstractRadarElement:getParentRadars()
	return self.parentRadars
end

function SkynetIADSAbstractRadarElement:clearParentRadars()
	self.parentRadars = {}
end

function SkynetIADSAbstractRadarElement:addChildRadar(childRadar)
	self:insertToTableIfNotAlreadyAdded(self.childRadars, childRadar)
end

function SkynetIADSAbstractRadarElement:getChildRadars()
	return self.childRadars
end

function SkynetIADSAbstractRadarElement:clearChildRadars()
	self.childRadars = {}
end

--TODO: unit test this method
function SkynetIADSAbstractRadarElement:getUsableChildRadars()
	local usableRadars = {}
	for i = 1, #self.childRadars do
		local childRadar = self.childRadars[i]
		if childRadar:hasWorkingPowerSource() and childRadar:hasActiveConnectionNode() then
			table.insert(usableRadars, childRadar)
		end
	end	
	return usableRadars
end

function SkynetIADSAbstractRadarElement:informChildrenOfStateChange()
	self:setToCorrectAutonomousState()
	local children = self:getChildRadars()
	for i = 1, #children do
		local childRadar = children[i]
		childRadar:setToCorrectAutonomousState()
	end
	self.iads:getMooseConnector():update()
end

function SkynetIADSAbstractRadarElement:setToCorrectAutonomousState()
	local parents = self:getParentRadars()
	for i = 1, #parents do
		local parent = parents[i]
		--if one parent exists that still is connected to the IADS, the SAM site does not have to go autonomous
		--Point defences waking up temporarily via setActAsEW(true) do not act as theater EW parents
		local parentIsPD = (parent.getIsAPointDefence and parent:getIsAPointDefence() == true)
		if not parentIsPD and self:hasActiveConnectionNode() and self.iads:isCommandCenterUsable() and parent:hasWorkingPowerSource() and parent:hasActiveConnectionNode() and parent:getActAsEW() == true and parent:isDestroyed() == false then
			if self.isAutonomous == true then
				self:resetAutonomousState()
			end
			return
		end
	end
	self:goAutonomous()
end


function SkynetIADSAbstractRadarElement:setAutonomousBehaviour(mode)
	local normalized = SkynetIADSAbstractRadarElement.normalizeAutonomousBehaviour(mode)
	if normalized ~= nil then
		self.autonomousBehaviour = normalized
	end
	return self
end

function SkynetIADSAbstractRadarElement:getAutonomousBehaviour()
	return self.autonomousBehaviour
end

function SkynetIADSAbstractRadarElement:resetAutonomousState()
	self.isAutonomous = false
	self:goDark()
end

function SkynetIADSAbstractRadarElement:goAutonomous()
	self.isAutonomous = true
	if self.autonomousBehaviour == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK then
		self:goDark()
	else
		self:goLive()
	end
end

function SkynetIADSAbstractRadarElement:getAutonomousState()
	return self.isAutonomous
end

function SkynetIADSAbstractRadarElement:getARMCapacityPerLauncher()
	return self.armCapacityPerLauncher or 1
end

function SkynetIADSAbstractRadarElement:setARMCapacityPerLauncher(capacity)
	if capacity and capacity > 0 then
		self.armCapacityPerLauncher = capacity
	end
	return self
end

function SkynetIADSAbstractRadarElement:getShellsPerEngagement()
	return self.shellsPerEngagement or SkynetIADSAbstractRadarElement.SHELLS_PER_ENGAGEMENT
end

function SkynetIADSAbstractRadarElement:getRemainingEngagementAmmo()
	local remaining = self:getRemainingNumberOfMissiles()
	local shells = self:getRemainingNumberOfShells()
	if shells and shells > 0 then
		local shellsPerBurst = self:getShellsPerEngagement()
		remaining = remaining + math.floor(shells / shellsPerBurst)
	end
	return remaining
end

function SkynetIADSAbstractRadarElement:getTotalARMCapacity()
	local launchers = self:getLaunchers()
	if launchers == nil then
		return 0
	end
	local aliveLaunchers = 0
	for i = 1, #launchers do
		local launcher = launchers[i]
		if launcher and (not launcher.isExist or launcher:isExist()) then
			aliveLaunchers = aliveLaunchers + 1
		end
	end
	return aliveLaunchers * self:getARMCapacityPerLauncher()
end

function SkynetIADSAbstractRadarElement:pointDefencesHaveRemainingAmmo(minNumberOfMissiles)
	local remainingEngagements = 0
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		local isAlive = (not pointDefence.isDestroyed or pointDefence:isDestroyed() == false)
		local hasPower = (not pointDefence.hasWorkingPowerSource or pointDefence:hasWorkingPowerSource() == true)
		local canDefendHARM = (not pointDefence.getCanEngageHARM or pointDefence:getCanEngageHARM() == true)
		if isAlive and hasPower and canDefendHARM then
			if pointDefence.getRemainingEngagementAmmo then
				remainingEngagements = remainingEngagements + pointDefence:getRemainingEngagementAmmo()
			else
				remainingEngagements = remainingEngagements + pointDefence:getRemainingNumberOfMissiles()
				if pointDefence.getRemainingNumberOfShells then
					local shells = pointDefence:getRemainingNumberOfShells()
					if shells and shells > 0 then
						remainingEngagements = remainingEngagements + math.floor(shells / SkynetIADSAbstractRadarElement.SHELLS_PER_ENGAGEMENT)
					end
				end
			end
		end
	end
	return self:hasRequiredNumberOfMissiles(minNumberOfMissiles, remainingEngagements)
end

function SkynetIADSAbstractRadarElement:hasRequiredNumberOfMissiles(minNumberOfMissiles, remainingMissiles)
	local returnValue = false
	if ( remainingMissiles > 0 and remainingMissiles >= minNumberOfMissiles ) then
		returnValue = true
	end
	return returnValue
end

function SkynetIADSAbstractRadarElement:hasRemainingAmmoToEngageMissiles(minNumberOfMissiles)
	local remainingEngagements = self:getRemainingEngagementAmmo()
	return self:hasRequiredNumberOfMissiles(minNumberOfMissiles, remainingEngagements)
end

-- Uses per-system arm_capacity (default 1 per alive launcher) so multi-channel SHORAD/C-RAMs evaluate saturation accurately
function SkynetIADSAbstractRadarElement:hasEnoughLaunchersToEngageMissiles(minNumberOfLaunchers)
	local capacity = self:getTotalARMCapacity()
	return self:hasRequiredNumberOfMissiles(minNumberOfLaunchers, capacity)
end

function SkynetIADSAbstractRadarElement:pointDefencesHaveEnoughLaunchers(minNumberOfLaunchers)
	local totalCapacity = 0
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		local isAlive = (not pointDefence.isDestroyed or pointDefence:isDestroyed() == false)
		local hasPower = (not pointDefence.hasWorkingPowerSource or pointDefence:hasWorkingPowerSource() == true)
		local canDefendHARM = (not pointDefence.getCanEngageHARM or pointDefence:getCanEngageHARM() == true)
		if isAlive and hasPower and canDefendHARM then
			local pdCapacity = 0
			if pointDefence.getTotalARMCapacity then
				pdCapacity = pointDefence:getTotalARMCapacity()
			elseif pointDefence.getLaunchers then
				pdCapacity = #pointDefence:getLaunchers()
			end
			-- Cap each PD's ARM capacity by its actual remaining engagement ammo so dry/low-ammo hulls cannot inflate capacity
			if pointDefence.getRemainingEngagementAmmo then
				local pdRemaining = pointDefence:getRemainingEngagementAmmo()
				pdCapacity = math.min(pdCapacity, pdRemaining)
			end
			totalCapacity = totalCapacity + pdCapacity
		end
	end
	return self:hasRequiredNumberOfMissiles(minNumberOfLaunchers, totalCapacity)
end

function SkynetIADSAbstractRadarElement:setIgnoreHARMSWhilePointDefencesHaveAmmo(state)
	self.iads:printOutputToLog("DEPRECATED: setIgnoreHARMSWhilePointDefencesHaveAmmo SAM Site will stay live automaticall as long as itself or it's point defences can defend against a HARM")
	return self
end

function SkynetIADSAbstractRadarElement:pruneMissilesInFlight()
	local now = (timer and timer.getTime and timer.getTime()) or 0
	local missilesInFlight = {}
	local activeSet = {}
	for i = 1, #self.missilesInFlight do
		local missile = self.missilesInFlight[i]
		local holdUntil = self.missileHoldUntil and self.missileHoldUntil[missile] or nil
		local holdActive = (holdUntil == nil) or (now < holdUntil)
		if missile and missile:isExist() and holdActive then
			table.insert(missilesInFlight, missile)
			activeSet[missile] = true
		end
	end
	self.missilesInFlight = missilesInFlight
	if self.missileHoldUntil then
		for m in pairs(self.missileHoldUntil) do
			if not activeSet[m] then
				self.missileHoldUntil[m] = nil
			end
		end
	end
end

function SkynetIADSAbstractRadarElement:hasMissilesInFlight()
	self:pruneMissilesInFlight()
	return #self.missilesInFlight > 0
end

function SkynetIADSAbstractRadarElement:getNumberOfMissilesInFlight()
	self:pruneMissilesInFlight()
	return #self.missilesInFlight
end

-- DCS does not send an event, when a missile is destroyed, so this method needs to be polled so that the missiles in flight are current, polling is done in the HARM Search call: evaluateIfTargetsContainHARMs
function SkynetIADSAbstractRadarElement:updateMissilesInFlight()
	self:pruneMissilesInFlight()
	self:goDarkIfOutOfAmmo()
	-- walder#87: once in-flight SARH/command missiles clear on an AUTONOMOUS_STATE_DARK site, go dark immediately
	if self:isAutonomousDark() and self:isActive() and #self.missilesInFlight == 0 then
		self:goDark()
	end
end

function SkynetIADSAbstractRadarElement:goDarkIfOutOfAmmo()
	if self:hasRemainingAmmo() == false and self:getActAsEW() == false then
		self:goDark()
	end
end

function SkynetIADSAbstractRadarElement:getActAsEW()
	return self.actAsEW
end	

function SkynetIADSAbstractRadarElement:setActAsEW(ewState)
	local normalized = SkynetIADSAbstractRadarElement.normalizeBoolean(ewState)
	if normalized ~= nil then
		local stateChange = false
		if normalized ~= self.actAsEW then
			stateChange = true
		end
		self.actAsEW = normalized
		if stateChange and not self:getIsAPointDefence() then
			self:informChildrenOfStateChange()
		end
	end
	if self.actAsEW == true then
		self:goLive()
	else
		self:goDark()
	end
	return self
end

function SkynetIADSAbstractRadarElement:getUnitsToAnalyse()
	local units = {}
	table.insert(units, self:getDCSRepresentation())
	if getmetatable(self:getDCSRepresentation()) == Group then
		units = self:getDCSRepresentation():getUnits()
	end
	return units
end

function SkynetIADSAbstractRadarElement:getRemainingNumberOfMissiles()
	local remainingNumberOfMissiles = 0
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		remainingNumberOfMissiles = remainingNumberOfMissiles + launcher:getRemainingNumberOfMissiles()
	end
	return remainingNumberOfMissiles
end

function SkynetIADSAbstractRadarElement:getInitialNumberOfMissiles()
	local initalNumberOfMissiles = 0
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		initalNumberOfMissiles = launcher:getInitialNumberOfMissiles() + initalNumberOfMissiles
	end
	return initalNumberOfMissiles
end

function SkynetIADSAbstractRadarElement:getRemainingNumberOfShells()
	local remainingNumberOfShells = 0
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		remainingNumberOfShells = remainingNumberOfShells + launcher:getRemainingNumberOfShells()
	end
	return remainingNumberOfShells
end

function SkynetIADSAbstractRadarElement:getInitialNumberOfShells()
	local initialNumberOfShells = 0
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		initialNumberOfShells = initialNumberOfShells + launcher:getInitialNumberOfShells()
	end
	return initialNumberOfShells
end

function SkynetIADSAbstractRadarElement:hasRemainingAmmo()
	--the launcher check is due to ew radars they have no launcher and no ammo and therefore are never out of ammo
	return ( #self.launchers == 0 ) or ((self:getRemainingNumberOfMissiles() > 0 ) or ( self:getRemainingNumberOfShells() > 0 ) )
end

function SkynetIADSAbstractRadarElement:getHARMDetectionChance()
	return self.harmDetectionChance
end

function SkynetIADSAbstractRadarElement:setHARMDetectionChance(chance)
	if chance and chance >= 0 and chance <= 100 then
		self.harmDetectionChance = chance
	end
	return self
end

local function createRadarComponent(unit, class, tableToAdd, unitPerformanceData)
	local samElement = class:create(unit)
	if type(unitPerformanceData) == "table" then
		if unitPerformanceData['fallback_range'] and samElement.setFallbackRange then
			samElement:setFallbackRange(unitPerformanceData['fallback_range'])
		end
		if unitPerformanceData['shell_range'] and samElement.setShellRange then
			samElement:setShellRange(unitPerformanceData['shell_range'])
		end
	end
	samElement:setupRangeData()
	table.insert(tableToAdd, samElement)
end

function SkynetIADSAbstractRadarElement:setupElements()
	local units = self:getUnitsToAnalyse()
	local unitTypeNames = {}
	for i = 1, #units do
		unitTypeNames[i] = units[i]:getTypeName()
	end

	self.searchRadars = {}
	self.trackingRadars = {}
	self.launchers = {}

	local candidates = {}
	for typeName, dataType in pairs(SkynetIADS.database) do
		local searchData = type(dataType['searchRadar']) == 'table' and dataType['searchRadar'] or nil
		local trackData = type(dataType['trackingRadar']) == 'table' and dataType['trackingRadar'] or nil
		local launchData = type(dataType['launchers']) == 'table' and dataType['launchers'] or nil
		local miscData = type(dataType['misc']) == 'table' and dataType['misc'] or nil

		local hasSearchRadar = (searchData ~= nil)
		local hasTrackingRadar = (trackData ~= nil)
		local hasLauncher = (launchData ~= nil)

		if hasLauncher then
			local matchedSearch = {}
			local matchedTrack = {}
			local matchedLaunch = {}
			local distinctSet = {}
			local distinctCount = 0
			local hasMiscMatch = false

			for i = 1, #units do
				local uType = unitTypeNames[i]
				if searchData and searchData[uType] ~= nil then
					table.insert(matchedSearch, { idx = i, perf = searchData[uType] })
					if not distinctSet[i] then
						distinctSet[i] = true
						distinctCount = distinctCount + 1
					end
				end
				if trackData and trackData[uType] ~= nil then
					table.insert(matchedTrack, { idx = i, perf = trackData[uType] })
					if not distinctSet[i] then
						distinctSet[i] = true
						distinctCount = distinctCount + 1
					end
				end
				if launchData and launchData[uType] ~= nil then
					table.insert(matchedLaunch, { idx = i, perf = launchData[uType] })
					if not distinctSet[i] then
						distinctSet[i] = true
						distinctCount = distinctCount + 1
					end
				end
				if miscData and miscData[uType] ~= nil then
					hasMiscMatch = true
				end
			end

			-- Completeness predicate: SR+TR+LN, SR+LN, TR+LN, or LN-only (EO/IR SHORADs)
			if (hasLauncher and hasSearchRadar and hasTrackingRadar and #matchedLaunch > 0 and #matchedSearch > 0 and #matchedTrack > 0)
				or (hasSearchRadar and hasLauncher and hasTrackingRadar == false and #matchedSearch > 0 and #matchedLaunch > 0)
				or (hasTrackingRadar and hasLauncher and hasSearchRadar == false and #matchedTrack > 0 and #matchedLaunch > 0)
				or (hasLauncher and hasSearchRadar == false and hasTrackingRadar == false and #matchedLaunch > 0) then
				local roleMaskScore = (hasTrackingRadar and 4 or 0) + (hasSearchRadar and 2 or 0) + (hasLauncher and 1 or 0)
				table.insert(candidates, {
					typeName = typeName,
					dataType = dataType,
					matchedSearch = matchedSearch,
					matchedTrack = matchedTrack,
					matchedLaunch = matchedLaunch,
					hasMiscMatch = hasMiscMatch,
					distinctMatchedUnits = distinctCount,
					roleMaskScore = roleMaskScore,
					canEngageHarm = (dataType['can_engage_harm'] == true),
					harmDetectionChance = dataType['harm_detection_chance'] or 0,
				})
			end
		end
	end

	if #candidates == 0 then
		return
	end

	table.sort(candidates, function(a, b)
		if a.hasMiscMatch ~= b.hasMiscMatch then
			return a.hasMiscMatch
		end
		if a.distinctMatchedUnits ~= b.distinctMatchedUnits then
			return a.distinctMatchedUnits > b.distinctMatchedUnits
		end
		if a.roleMaskScore ~= b.roleMaskScore then
			return a.roleMaskScore > b.roleMaskScore
		end
		if a.canEngageHarm ~= b.canEngageHarm then
			return a.canEngageHarm
		end
		if a.harmDetectionChance ~= b.harmDetectionChance then
			return a.harmDetectionChance > b.harmDetectionChance
		end
		return a.typeName < b.typeName
	end)

	local claimedSearch = {}
	local claimedTrack = {}
	local claimedLaunch = {}

	local acceptedCount = 0
	local primaryNatoName = nil
	local maxHarmDetectionChance = nil
	local anyCanEngageHARM = false
	local allFireOnMarch = true
	local maxArmCapacity = 1
	local maxShellsPerEngagement = nil

	for c = 1, #candidates do
		local cand = candidates[c]
		local newSearch = {}
		local newTrack = {}
		local newLaunch = {}

		for i = 1, #cand.matchedSearch do
			local m = cand.matchedSearch[i]
			if not claimedSearch[m.idx] then
				table.insert(newSearch, m)
			end
		end
		for i = 1, #cand.matchedTrack do
			local m = cand.matchedTrack[i]
			if not claimedTrack[m.idx] then
				table.insert(newTrack, m)
			end
		end
		for i = 1, #cand.matchedLaunch do
			local m = cand.matchedLaunch[i]
			if not claimedLaunch[m.idx] then
				table.insert(newLaunch, m)
			end
		end

		if (#newSearch + #newTrack + #newLaunch) > 0 then
			acceptedCount = acceptedCount + 1
			for i = 1, #newSearch do
				local m = newSearch[i]
				claimedSearch[m.idx] = true
				createRadarComponent(units[m.idx], SkynetIADSSAMSearchRadar, self.searchRadars, m.perf)
			end
			for i = 1, #newTrack do
				local m = newTrack[i]
				claimedTrack[m.idx] = true
				createRadarComponent(units[m.idx], SkynetIADSSAMTrackingRadar, self.trackingRadars, m.perf)
			end
			for i = 1, #newLaunch do
				local m = newLaunch[i]
				claimedLaunch[m.idx] = true
				createRadarComponent(units[m.idx], SkynetIADSSAMLauncher, self.launchers, m.perf)
			end

			local dt = cand.dataType
			if primaryNatoName == nil and dt['name'] and dt['name']['NATO'] then
				primaryNatoName = dt['name']['NATO']
			end
			local harmChance = dt['harm_detection_chance']
			if harmChance ~= nil and (maxHarmDetectionChance == nil or harmChance > maxHarmDetectionChance) then
				maxHarmDetectionChance = harmChance
			end
			if dt['can_engage_harm'] == true then
				anyCanEngageHARM = true
			end
			if dt['fire_on_march'] ~= true then
				allFireOnMarch = false
			end
			local armCap = dt['arm_capacity'] or 1
			if armCap > maxArmCapacity then
				maxArmCapacity = armCap
			end
			local shells = dt['shells_per_engagement']
			if shells and shells > 0 and (maxShellsPerEngagement == nil or shells > maxShellsPerEngagement) then
				maxShellsPerEngagement = shells
			end
		end
	end

	if acceptedCount > 0 then
		if maxHarmDetectionChance ~= nil then
			self:setHARMDetectionChance(maxHarmDetectionChance)
		end
		self.dataBaseSupportedTypesCanEngageHARM = anyCanEngageHARM
		self.dataBaseSupportedTypesCanFireOnMarch = allFireOnMarch
		self.armCapacityPerLauncher = maxArmCapacity
		if maxShellsPerEngagement ~= nil then
			self.shellsPerEngagement = maxShellsPerEngagement
		end
		self:setCanEngageHARM(self.dataBaseSupportedTypesCanEngageHARM)
		if primaryNatoName ~= nil then
			self:buildNatoName(primaryNatoName)
		end
		if (#self.launchers > 0 or #self.searchRadars > 0 or #self.trackingRadars > 0)
			and self.iads and self.iads.registerElementLaunchers then
			self.iads:registerElementLaunchers(self)
		end
	end
end

function SkynetIADSAbstractRadarElement:setCanEngageHARM(canEngage)
	local normalized = SkynetIADSAbstractRadarElement.normalizeBoolean(canEngage)
	if normalized ~= nil then
		self.canEngageHARM = normalized
		if ( normalized == true and self:getCanEngageAirWeapons() == false ) then
			self:setCanEngageAirWeapons(true)
		end
	end
	return self
end

function SkynetIADSAbstractRadarElement:getCanEngageHARM()
	return self.canEngageHARM
end

function SkynetIADSAbstractRadarElement:setCanEngageAirWeapons(engageAirWeapons)
	local normalized = SkynetIADSAbstractRadarElement.normalizeBoolean(engageAirWeapons)
	if normalized == nil then
		return self
	end
	if self:isDestroyed() == false then
		local controller = self:isGroundUnit() and self:getController() or nil
		if ( normalized == true ) then
			if controller then
				controller:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ENGAGE_AIR_WEAPONS, true)
			end
			--its important that we set var to true here, to prevent recursion in setCanEngageHARM
			self.engageAirWeapons = true
			--we set the original value we got when loading info about the SAM site
			self:setCanEngageHARM(self.dataBaseSupportedTypesCanEngageHARM)
		else
			if controller then
				controller:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ENGAGE_AIR_WEAPONS, false)
			end
			self:setCanEngageHARM(false)
			self.engageAirWeapons = false
		end
	end
	return self
end

function SkynetIADSAbstractRadarElement:getCanEngageAirWeapons()
	return self.engageAirWeapons
end

function SkynetIADSAbstractRadarElement:buildNatoName(natoName)
	--we shorten the SA-XX names and don't return their code names eg goa, gainful..
	local pos = natoName:find(" ")
	local prefix = natoName:sub(1, 2)
	if string.lower(prefix) == 'sa' and pos ~= nil then
		self.natoName = natoName:sub(1, (pos-1))
	else
		self.natoName = natoName
	end
end

function SkynetIADSAbstractRadarElement:analyseAndAddUnit(class, tableToAdd, unitData)
	local units = self:getUnitsToAnalyse()
	for i = 1, #units do
		local unit = units[i]
		self:buildSingleUnit(unit, class, tableToAdd, unitData)
	end
end

function SkynetIADSAbstractRadarElement:buildSingleUnit(unit, class, tableToAdd, unitData)
	local unitTypeName = unit:getTypeName()
	for unitName, unitPerformanceData in pairs(unitData) do
		if unitName == unitTypeName then
			local samElement = class:create(unit)
			if type(unitPerformanceData) == "table" then
				if unitPerformanceData['fallback_range'] and samElement.setFallbackRange then
					samElement:setFallbackRange(unitPerformanceData['fallback_range'])
				end
				if unitPerformanceData['shell_range'] and samElement.setShellRange then
					samElement:setShellRange(unitPerformanceData['shell_range'])
				end
			end
			samElement:setupRangeData()
			table.insert(tableToAdd, samElement)
		end
	end
end

function SkynetIADSAbstractRadarElement:getController()
	local dcsRepresentation = self:getDCSRepresentation()
	if dcsRepresentation:isExist() then
		return dcsRepresentation:getController()
	else
		return nil
	end
end

function SkynetIADSAbstractRadarElement:getLaunchers()
	return self.launchers
end

function SkynetIADSAbstractRadarElement:getSearchRadars()
	return self.searchRadars
end

function SkynetIADSAbstractRadarElement:getTrackingRadars()
	return self.trackingRadars
end

function SkynetIADSAbstractRadarElement:getRadars()
	local radarUnits = {}	
	for i = 1, #self.searchRadars do
		table.insert(radarUnits, self.searchRadars[i])
	end	
	for i = 1, #self.trackingRadars do
		table.insert(radarUnits, self.trackingRadars[i])
	end
	return radarUnits
end

function SkynetIADSAbstractRadarElement:setGoLiveRangeInPercent(percent)
	if percent ~= nil then
		self.firingRangePercent = percent	
		for i = 1, #self.launchers do
			local launcher = self.launchers[i]
			launcher:setFiringRangePercent(self.firingRangePercent)
		end
		for i = 1, #self.searchRadars do
			local radar = self.searchRadars[i]
			radar:setFiringRangePercent(self.firingRangePercent)
		end
	end
	return self
end

function SkynetIADSAbstractRadarElement:getGoLiveRangeInPercent()
	return self.firingRangePercent
end

function SkynetIADSAbstractRadarElement:setEngagementZone(engagementZone)
	local normalized = SkynetIADSAbstractRadarElement.normalizeEngagementZone(engagementZone)
	if normalized ~= nil then
		self.goLiveRange = normalized
	end
	return self
end

function SkynetIADSAbstractRadarElement:getEngagementZone()
	return self.goLiveRange
end

function SkynetIADSAbstractRadarElement:getReferenceUnits()
	local radars = self:getRadars()
	if #radars > 0 then
		return radars
	end
	return self:getLaunchers()
end

function SkynetIADSAbstractRadarElement:getDistanceMetersToContact(contact)
	local referenceUnits = self:getReferenceUnits()
	local minDist = nil
	local contactPos = contact:getPosition().p
	for i = 1, #referenceUnits do
		local refUnit = referenceUnits[i]
		if refUnit:isExist() then
			local dist = mist.utils.get2DDist(refUnit:getPosition().p, contactPos)
			if minDist == nil or dist < minDist then
				minDist = dist
			end
		end
	end
	return minDist
end

function SkynetIADSAbstractRadarElement:getPointDefenceEngagementRangeInMeters()
	local maxRange = 0
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		if launcher:isExist() then
			maxRange = math.max(maxRange, launcher:getRange() or 0)
		end
	end
	if maxRange == 0 then
		for i = 1, #self.searchRadars do
			local radar = self.searchRadars[i]
			if radar:isExist() then
				maxRange = math.max(maxRange, radar:getMaxRangeFindingTarget() or 0)
			end
		end
	end
	if maxRange == 0 then
		maxRange = SkynetIADSAbstractRadarElement.PD_FALLBACK_RANGE_METERS
	end
	return maxRange
end

function SkynetIADSAbstractRadarElement:getPointDefenceWakeRangeInMeters(speedKT)
	local pdRange = self:getPointDefenceEngagementRangeInMeters()
	local rangeByMultiplier = pdRange * SkynetIADSAbstractRadarElement.PD_WAKE_RANGE_MULTIPLIER
	local rangeByLead = pdRange
	if speedKT and speedKT > 0 then
		local speedMPS = speedKT * 0.514444
		local leadMeters = math.min(speedMPS * SkynetIADSAbstractRadarElement.PD_WAKE_LEAD_SECONDS, SkynetIADSAbstractRadarElement.PD_WAKE_MAX_LEAD_METERS)
		rangeByLead = pdRange + leadMeters
	end
	return math.max(rangeByMultiplier, rangeByLead)
end

function SkynetIADSAbstractRadarElement:isIncomingMunitionStillThreatening(munitionContact)
	if not munitionContact then
		return false
	end
	if munitionContact:getAge() >= self.objectsIdentifiedAsHarmsMaxTargetAge then
		return false
	end
	if munitionContact.isExist and not munitionContact:isExist() then
		return false
	end
	if #self.pointDefences == 0 then
		return false
	end
	local speedKT = (munitionContact.getGroundSpeedInKnots and munitionContact:getGroundSpeedInKnots(0)) or 0
	-- Small 1.15x exit hysteresis prevents boundary flapping while releasing PDs once a transiting cruise missile flies away
	return self:isMunitionWithinAnyPointDefenceWakeRange(munitionContact, speedKT, 1.15)
end

function SkynetIADSAbstractRadarElement:hasActiveIncomingMunitions()
	for i = 1, #self.objectsIdentifiedAsHarms do
		local harm = self.objectsIdentifiedAsHarms[i]
		if harm and harm:getAge() < self.objectsIdentifiedAsHarmsMaxTargetAge and (not harm.isExist or harm:isExist()) then
			return true
		end
	end
	for i = 1, #self.objectsIdentifiedAsIncomingMunitions do
		local munition = self.objectsIdentifiedAsIncomingMunitions[i]
		if self:isIncomingMunitionStillThreatening(munition) then
			return true
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:goLive()
	if self.aiState == true then
		self:syncExternalJammerROE()
		return
	end
	if ( self.aiState == false and self:hasWorkingPowerSource() and self.harmSilenceID == nil and not self:isAutonomousDark() )
	and (self:hasRemainingAmmo() == true  )
	then
		if self:isDestroyed() == false then
			if self:isNavalUnit() then
				local cont = self:getGroupController()
				if cont then
					if not self:isJammedByExternalEW() then
						cont:setOption(SkynetIADSAbstractRadarElement.NAVAL_OPT_ROE, SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_OPEN_FIRE)
						self.roeDeferredByExternalJam = false
					else
						self.roeDeferredByExternalJam = true
					end
				end
			elseif self:isAirUnit() then
				if self:getDCSRepresentation().enableEmission then
					self:getDCSRepresentation():enableEmission(true)
				end
			else
				local cont = self:getController()
				if cont then
					cont:setOnOff(true)
					self:disableNativeEvasionOfARM()
					cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ALARM_STATE, SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_RED)
					if not self:isJammedByExternalEW() then
						cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ROE, SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_OPEN_FIRE)
						self.roeDeferredByExternalJam = false
					else
						self.roeDeferredByExternalJam = true
					end
				end
				self:getDCSRepresentation():enableEmission(true)
			end
			self.goLiveTime = timer.getTime()
			self.aiState = true
		end
		self:syncDarkGroupState()
		-- Do not put point defences back to sleep while munitions are actively closing on the site
		if not self:hasActiveIncomingMunitions() then
			self:pointDefencesStopActingAsEW()
		end
		if  self.iads:getDebugSettings().radarWentLive then
			self.iads:printOutputToLog("GOING LIVE: "..self:getDescription())
		end
		self:scanForHarms()
	end
end

function SkynetIADSAbstractRadarElement:pointDefencesStopActingAsEW()
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		pointDefence:setActAsEW(false)
	end
end


function SkynetIADSAbstractRadarElement:isHARMTrackedByOtherActiveRadar(harmContact)
	if not harmContact then
		return false
	end
	if harmContact.isExist and not harmContact:isExist() then
		return true
	end
	local updateInterval = (self.iads and self.iads.contactUpdateInterval) or 5
	local maxExternalTrackAge = math.max(updateInterval * 2, 10)
	if harmContact.getAge and harmContact:getAge() > maxExternalTrackAge then
		return false
	end
	if not harmContact.getAbstractRadarElementsDetected then
		return false
	end
	local radars = harmContact:getAbstractRadarElementsDetected()
	if not radars then
		return false
	end
	for i = 1, #radars do
		local radar = radars[i]
		if radar and radar ~= self then
			local isAlive = (not radar.isDestroyed or radar:isDestroyed() == false)
			local hasPower = (not radar.hasWorkingPowerSource or radar:hasWorkingPowerSource() == true)
			local hasConnection = (not radar.hasActiveConnectionNode or radar:hasActiveConnectionNode() == true)
			local isActive = (radar.isActive and radar:isActive() == true)
			local isEvading = (radar.isDefendingHARM and radar:isDefendingHARM() == true)
			if isAlive and hasPower and hasConnection and isActive and not isEvading then
				return true
			end
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:areAllTrackedHARMsCoveredByOtherActiveRadars()
	local hasLiveHARM = false
	for i = 1, #self.objectsIdentifiedAsHarms do
		local harm = self.objectsIdentifiedAsHarms[i]
		if harm and (not harm.isExist or harm:isExist()) then
			hasLiveHARM = true
			if not self:isHARMTrackedByOtherActiveRadar(harm) then
				return false
			end
		end
	end
	return hasLiveHARM
end

function SkynetIADSAbstractRadarElement:goDark()
	local hasPower = self:hasWorkingPowerSource()
	local canGoDark = false
	if hasPower == false then
		-- Unpowered radar cannot emit: go dark immediately regardless of contacts or missiles in flight
		canGoDark = true
	elseif self.aiState == true then
		if self.harmSilenceID ~= nil then
			canGoDark = true
		elseif self:isAutonomousDark() and self:hasMissilesInFlight() == false then
			-- walder#87: live site losing C2 under AUTONOMOUS_STATE_DARK shuts down once in-flight missiles clear
			canGoDark = true
		elseif self:hasMissilesInFlight() == false and (#self:getDetectedTargets() == 0 or self:hasRemainingAmmo() == false) then
			canGoDark = true
		end
	end
	if canGoDark then
		if self:isDestroyed() == false and not self:isNavalUnit() then
			if self:getDCSRepresentation().enableEmission then
				self:getDCSRepresentation():enableEmission(false)
			end
		end
		-- point defence will only go live if the Radar Emitting site it is protecting goes dark due to defending against a HARM
		if (self.harmSilenceID ~= nil) then
			if #self.objectsIdentifiedAsHarms == 0 or self:getAutonomousState() == true or not self:areAllTrackedHARMsCoveredByOtherActiveRadars() then
				self:pointDefencesGoLive()
			else
				self:pointDefencesGoLiveForTrackedMunitions()
			end
			if self:isDestroyed() == false and self:isGroundUnit() then
				local controller = self:getController()
				if controller then
					if self:shouldUseLegacyAIOnOffForStationaryHARM() then
						-- Optional legacy opt-in strictly for stationary sites if a future DCS MP patch regresses enableEmission(false)
						controller:setOnOff(false)
					else
						-- DCS 2.9: enableEmission(false) + ALARM_STATE.GREEN lets ActMobile SAMs drive away instead of freezing in place
						controller:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ALARM_STATE, SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_GREEN)
					end
				end
			end
		end
		self.aiState = false
		self:stopScanningForHARMs()
		self.cachedTargets = {}
		self:syncDarkGroupState()
		if self.iads:getDebugSettings().samWentDark then
			self.iads:printOutputToLog("GOING DARK: "..self:getDescription())
		end
	end
end

function SkynetIADSAbstractRadarElement:pointDefencesGoLive()
	local setActive = false
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		local isAlive = (not pointDefence.isDestroyed or pointDefence:isDestroyed() == false)
		local hasPower = (not pointDefence.hasWorkingPowerSource or pointDefence:hasWorkingPowerSource() == true)
		local hasAmmo = (not pointDefence.hasRemainingAmmo or pointDefence:hasRemainingAmmo() == true)
		if isAlive and hasPower and hasAmmo and ( pointDefence:getActAsEW() == false ) then
			setActive = true
			pointDefence:setActAsEW(true)
		end
	end
	return setActive
end

function SkynetIADSAbstractRadarElement:pointDefencesGoLiveForMunition(munitionContact, speedKT)
	local setActive = false
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		local isAlive = (not pointDefence.isDestroyed or pointDefence:isDestroyed() == false)
		local hasPower = (not pointDefence.hasWorkingPowerSource or pointDefence:hasWorkingPowerSource() == true)
		local hasAmmo = (not pointDefence.hasRemainingAmmo or pointDefence:hasRemainingAmmo() == true)
		if isAlive and hasPower and hasAmmo then
			local distMeters = nil
			if pointDefence.getDistanceMetersToContact then
				distMeters = pointDefence:getDistanceMetersToContact(munitionContact)
			end
			if distMeters == nil then
				distMeters = self:getDistanceMetersToContact(munitionContact)
			end
			local wakeRangeMeters = nil
			if pointDefence.getPointDefenceWakeRangeInMeters then
				wakeRangeMeters = pointDefence:getPointDefenceWakeRangeInMeters(speedKT)
			end
			if distMeters == nil or wakeRangeMeters == nil or distMeters <= wakeRangeMeters then
				if pointDefence:getActAsEW() == false then
					setActive = true
					pointDefence:setActAsEW(true)
				end
			end
		end
	end
	return setActive
end

function SkynetIADSAbstractRadarElement:isMunitionWithinAnyPointDefenceWakeRange(munitionContact, speedKT, rangeScale)
	local scale = rangeScale or 1.0
	for i = 1, #self.pointDefences do
		local pointDefence = self.pointDefences[i]
		local isAlive = (not pointDefence.isDestroyed or pointDefence:isDestroyed() == false)
		local hasPower = (not pointDefence.hasWorkingPowerSource or pointDefence:hasWorkingPowerSource() == true)
		local hasAmmo = (not pointDefence.hasRemainingAmmo or pointDefence:hasRemainingAmmo() == true)
		if isAlive and hasPower and hasAmmo then
			local distMeters = nil
			if pointDefence.getDistanceMetersToContact then
				distMeters = pointDefence:getDistanceMetersToContact(munitionContact)
			end
			if distMeters == nil then
				distMeters = self:getDistanceMetersToContact(munitionContact)
			end
			if distMeters ~= nil and pointDefence.getPointDefenceWakeRangeInMeters then
				if distMeters <= (pointDefence:getPointDefenceWakeRangeInMeters(speedKT) * scale) then
					return true
				end
			end
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:pointDefencesGoLiveForTrackedMunitions()
	local setActive = false
	for i = 1, #self.objectsIdentifiedAsHarms do
		local harm = self.objectsIdentifiedAsHarms[i]
		if harm and (not harm.isExist or harm:isExist()) then
			if self:pointDefencesGoLiveForMunition(harm, harm:getGroundSpeedInKnots(0)) then
				setActive = true
			end
		end
	end
	for i = 1, #self.objectsIdentifiedAsIncomingMunitions do
		local munition = self.objectsIdentifiedAsIncomingMunitions[i]
		if munition and (not munition.isExist or munition:isExist()) then
			if self:pointDefencesGoLiveForMunition(munition, munition:getGroundSpeedInKnots(0)) then
				setActive = true
			end
		end
	end
	return setActive
end

function SkynetIADSAbstractRadarElement:isActive()
	return self.aiState
end

function SkynetIADSAbstractRadarElement:isTargetInRange(target)

	local hasWorkingSearchRadar = self:hasWorkingSearchRadars()
	local isSearchRadarInRange = false
	local isTrackingRadarInRange = false
	local isLauncherInRange = false
	for i = 1, #self.searchRadars do
		local searchRadar = self.searchRadars[i]
		if searchRadar:isInRange(target) then
			isSearchRadarInRange = true
			break
		end
	end
	
	if not hasWorkingSearchRadar or self.goLiveRange == SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_KILL_ZONE then
		
		isLauncherInRange = ( #self.launchers == 0 )
		for i = 1, #self.launchers do
			local launcher = self.launchers[i]
			if launcher:isInRange(target) then
				isLauncherInRange = true
				break
			end
		end
		
		isTrackingRadarInRange = ( #self.trackingRadars == 0 )
		for i = 1, #self.trackingRadars do
			local trackingRadar = self.trackingRadars[i]
			if trackingRadar:isInRange(target) then
				isTrackingRadarInRange = true
				break
			end
		end
	else
		isLauncherInRange = true
		isTrackingRadarInRange = true
	end
	return  ((isSearchRadarInRange or not hasWorkingSearchRadar) and isTrackingRadarInRange and isLauncherInRange )
end

function SkynetIADSAbstractRadarElement:isInRadarDetectionRangeOf(abstractRadarElement)
	local radars = self:getReferenceUnits()
	local abstractRadarElementRadars = abstractRadarElement:getRadars()
	for i = 1, #radars do
		local radar = radars[i]
		for j = 1, #abstractRadarElementRadars do
			local abstractRadarElementRadar = abstractRadarElementRadars[j]
			if  abstractRadarElementRadar:isExist() and radar:isExist() then
				local distance = self:getDistanceToUnit(radar:getDCSRepresentation():getPosition().p, abstractRadarElementRadar:getDCSRepresentation():getPosition().p)	
				if abstractRadarElementRadar:getMaxRangeFindingTarget() >= distance then
					return true
				end
			end
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:getDistanceToUnit(unitPosA, unitPosB)
	return mist.utils.round(mist.utils.get2DDist(unitPosA, unitPosB, 0))
end

function SkynetIADSAbstractRadarElement:hasWorkingRadar()
	local radars = self:getRadars()
	for i = 1, #radars do
		local radar = radars[i]
		if radar:isRadarWorking() == true then
			return true
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:hasWorkingSearchRadars()
	for i = 1, #self.searchRadars do
		local radar = self.searchRadars[i]
		if radar:isRadarWorking() == true then
			return true
		end
	end
	return false
end

function SkynetIADSAbstractRadarElement:jam(successProbability)
	if self:isDestroyed() == false then
		local controller = self:isNavalUnit() and self:getGroupController() or self:getController()
		if not controller then
			return
		end
		local roeId, roeHold, roeOpen
		if self:isNavalUnit() then
			roeId = SkynetIADSAbstractRadarElement.NAVAL_OPT_ROE
			roeHold = SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_WEAPON_HOLD
			roeOpen = SkynetIADSAbstractRadarElement.NAVAL_VAL_ROE_OPEN_FIRE
		elseif self:isGroundUnit() then
			roeId = SkynetIADSAbstractRadarElement.GROUND_OPT_ROE
			roeHold = SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_WEAPON_HOLD
			roeOpen = SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_OPEN_FIRE
		else
			return
		end
		local probability = math.random(1, 100)
		if self.iads:getDebugSettings().jammerProbability then
			self.iads:printOutputToLog("JAMMER: "..self:getDescription()..": Probability: "..successProbability)
		end
		if successProbability > probability then
			controller:setOption(roeId, roeHold)
			if self.iads:getDebugSettings().jammerProbability then
				self.iads:printOutputToLog("JAMMER: "..self:getDescription()..": jammed, setting to weapon hold")
			end
		else
			if not self:isJammedByExternalEW() then
				controller:setOption(roeId, roeOpen)
				self.roeDeferredByExternalJam = false
				if self.iads:getDebugSettings().jammerProbability then
					self.iads:printOutputToLog("JAMMER: "..self:getDescription()..": jammed, setting to open fire")
				end
			else
				self.roeDeferredByExternalJam = true
			end
		end
		self.lastJammerUpdate = timer:getTime()
	end
end

function SkynetIADSAbstractRadarElement:scanForHarms()
	self:stopScanningForHARMs()
	local interval = SkynetIADSAbstractRadarElement.HARM_SCAN_INTERVAL_SECONDS
	local startTime = (self.iads and self.iads.getNextHarmScanStartTime and self.iads:getNextHarmScanStartTime(interval)) or (timer.getTime() + 1)
	self.harmScanID = mist.scheduleFunction(SkynetIADSAbstractRadarElement.evaluateIfTargetsContainHARMs, {self}, startTime, interval)
end

function SkynetIADSAbstractRadarElement:isScanningForHARMs()
	return self.harmScanID ~= nil
end

function SkynetIADSAbstractRadarElement:isDefendingHARM()
	return self.harmSilenceID ~= nil
end

function SkynetIADSAbstractRadarElement:stopScanningForHARMs()
	mist.removeFunction(self.harmScanID)
	self.harmScanID = nil
end

function SkynetIADSAbstractRadarElement:goSilentToEvadeHARM(timeToImpact)
	if not self:isGroundUnit() then
		return
	end
	mist.removeFunction(self.harmSilenceID)
	self.harmSilenceID = nil
	self.harmShutdownTime = 0
	if ( timeToImpact == nil ) then
		timeToImpact = 0
	end
	
	self.minHarmShutdownTime = self:calculateMinimalShutdownTimeInSeconds(timeToImpact)
	self.maxHarmShutDownTime = self:calculateMaximalShutdownTimeInSeconds(self.minHarmShutdownTime)
	
	self.harmShutdownTime = self:calculateHARMShutdownTime()
	if self.iads:getDebugSettings().harmDefence then
		self.iads:printOutputToLog("HARM DEFENCE SHUTTING DOWN: "..self:getDCSName().." | FOR: "..self.harmShutdownTime.." seconds | TTI: "..timeToImpact)
	end
	self.harmSilenceID = mist.scheduleFunction(SkynetIADSAbstractRadarElement.finishHarmDefence, {self}, timer.getTime() + self.harmShutdownTime, 1)
	self:goDark()

	-- if we are a mobile SkynetIADSSamSite and harmShutdownTime exceeds mobileMaxEmissionTime, relocate now
	if(getmetatable(self) == SkynetIADSSamSite and self:getActMobile() and not self:getIsAPointDefence() and not self:getAutonomousState() and self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_SHOOT and timer.getTime() + self.harmShutdownTime > self.mobilePhaseBeginTime + self.mobilePhaseEmissionTimeMax) then
		self:relocateNow(self:selectNewLocation())
	end
end

function SkynetIADSAbstractRadarElement:getHARMShutdownTime()
	return self.harmShutdownTime
end

function SkynetIADSAbstractRadarElement:calculateHARMShutdownTime()
	local shutDownTime = math.random(self.minHarmShutdownTime, self.maxHarmShutDownTime)
	return shutDownTime
end

function SkynetIADSAbstractRadarElement.finishHarmDefence(self)
	mist.removeFunction(self.harmSilenceID)
	self.harmSilenceID = nil
	self.harmShutdownTime = 0

	self:cleanUpOldObjectsIdentifiedAsHARMS()
	if not self:hasActiveIncomingMunitions() then
		self:pointDefencesStopActingAsEW()
	end
	
	if ( self:getAutonomousState() == true ) then
		self:goAutonomous()
	end	
end

function SkynetIADSAbstractRadarElement:getDetectedTargets()
	if ( timer.getTime() - self.cachedTargetsCurrentAge > self.cachedTargetsMaxAge ) or ( timer.getTime() - self.goLiveTime < self.noCacheActiveForSecondsAfterGoLive ) then
		self.cachedTargets = {}
		self.cachedTargetsCurrentAge = timer.getTime()
		if self:hasWorkingPowerSource() and self:isDestroyed() == false then
			local targets = self:getController():getDetectedTargets(Controller.Detection.RADAR)
			for i = 1, #targets do
				local target = targets[i]
				-- there are cases when a destroyed object is still visible as a target to the radar, don't add it, will cause errors everywhere the dcs object is accessed
				if target.object then
					local iadsTarget = SkynetIADSContact:create(target, self)
					iadsTarget:refresh()
					if self:isTargetInRange(iadsTarget) then
						table.insert(self.cachedTargets, iadsTarget)
					end
				end
			end
		end
	end
	return self.cachedTargets
end

function SkynetIADSAbstractRadarElement:getSecondsToImpact(distanceNM, speedKT)
	local tti = 0
	if speedKT > 0 then
		tti = mist.utils.round((distanceNM / speedKT) * 3600, 0)
		if tti < 0 then
			tti = 0
		end
	end
	return tti
end

function SkynetIADSAbstractRadarElement:getDistanceInMetersToContact(radarUnit, point)
	return mist.utils.round(mist.utils.get3DDist(radarUnit:getPosition().p, point), 0)
end

function SkynetIADSAbstractRadarElement:calculateMinimalShutdownTimeInSeconds(timeToImpact)
	return timeToImpact + self.minHarmPresetShutdownTime
end

function SkynetIADSAbstractRadarElement:calculateMaximalShutdownTimeInSeconds(minShutdownTime)	
	return minShutdownTime + mist.random(1, self.maxHarmPresetShutdownTime)
end

function SkynetIADSAbstractRadarElement:calculateImpactPoint(target, distanceInMeters)
	-- distance needs to be incremented by a certain value for ip calculation to work, check why presumably due to rounding errors in the previous distance calculation
	return land.getIP(target:getPosition().p, target:getPosition().x, distanceInMeters + 50)
end

function SkynetIADSAbstractRadarElement:shallReactToHARM()
	return self.harmDetectionChance >=  math.random(1, 100)
end

-- will only check for missiles, if DCS ads AAA than can engage HARMs then this code must be updated:
function SkynetIADSAbstractRadarElement:shallIgnoreHARMShutdown()
	local numOfHarms = self:getNumberOfObjectsItentifiedAsHARMS()
	--[[
	self.iads:printOutputToLog("Self enough launchers: "..tostring(self:hasEnoughLaunchersToEngageMissiles(numOfHarms)))
	self.iads:printOutputToLog("Self enough missiles: "..tostring(self:hasRemainingAmmoToEngageMissiles(numOfHarms)))
	self.iads:printOutputToLog("PD enough missiles: "..tostring(self:pointDefencesHaveRemainingAmmo(numOfHarms)))
	self.iads:printOutputToLog("PD enough launchers: "..tostring(self:pointDefencesHaveEnoughLaunchers(numOfHarms)))
	--]]
	return ( ((self:hasEnoughLaunchersToEngageMissiles(numOfHarms) and self:hasRemainingAmmoToEngageMissiles(numOfHarms) and self:getCanEngageHARM()) or (self:pointDefencesHaveRemainingAmmo(numOfHarms) and self:pointDefencesHaveEnoughLaunchers(numOfHarms))))
end

function SkynetIADSAbstractRadarElement:getHARMLookaheadNM(speedKT)
	local dynamicNM = 0
	if speedKT and speedKT > 0 then
		dynamicNM = (speedKT / 3600) * SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_TTI_SECONDS
	end
	local lookaheadNM = math.max(SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_NM, dynamicNM)
	if lookaheadNM > SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_MAX_NM then
		lookaheadNM = SkynetIADSAbstractRadarElement.HARM_LOOKAHEAD_MAX_NM
	end
	return lookaheadNM
end

function SkynetIADSAbstractRadarElement:informOfHARM(harmContact)
	if not self:isGroundUnit() then
		return
	end
	local radars = self:getReferenceUnits()
	local speedKT = harmContact:getGroundSpeedInKnots(0)
	local lookaheadNM = self:getHARMLookaheadNM(speedKT)
	local shortestTTI = nil
	local threatDetected = false
	for j = 1, #radars do
		local radar = radars[j]
		if radar:isExist() then
			local distanceNM = mist.utils.metersToNM(self:getDistanceInMetersToContact(radar, harmContact:getPosition().p))
			local harmToSAMHeading = mist.utils.toDegree(mist.utils.getHeadingPoints(harmContact:getPosition().p, radar:getPosition().p))
			local harmToSAMAspect = self:calculateAspectInDegrees(harmContact:getMagneticHeading(), harmToSAMHeading)
			local secondsToImpact = self:getSecondsToImpact(distanceNM, speedKT)
			if ( harmToSAMAspect < SkynetIADSAbstractRadarElement.HARM_TO_SAM_ASPECT and distanceNM < lookaheadNM ) then
				threatDetected = true
				if shortestTTI == nil or secondsToImpact < shortestTTI then
					shortestTTI = secondsToImpact
				end
			end
		end
	end
	if threatDetected then
		self:addObjectIdentifiedAsHARM(harmContact)
		if ( #self:getPointDefences() > 0 and self:pointDefencesGoLiveForMunition(harmContact, speedKT) == true and self.iads:getDebugSettings().harmDefence ) then
			self.iads:printOutputToLog("POINT DEFENCES GOING LIVE FOR: "..self:getDCSName().." | TTI: "..tostring(shortestTTI))
		end
		if ( self:getIsAPointDefence() == false and ( self:isDefendingHARM() == false or ( self:getHARMShutdownTime() < shortestTTI ) ) and self:shallIgnoreHARMShutdown() == false) then
			self:goSilentToEvadeHARM(shortestTTI)
		end
	end
end

function SkynetIADSAbstractRadarElement:informOfIncomingMunition(munitionContact)
	if #self:getPointDefences() == 0 then
		return
	end
	local referenceUnits = self:getReferenceUnits()
	local speedKT = munitionContact:getGroundSpeedInKnots(0)
	local headingTowardSite = false
	for j = 1, #referenceUnits do
		local unit = referenceUnits[j]
		if unit:isExist() then
			local distanceMeters = self:getDistanceInMetersToContact(unit, munitionContact:getPosition().p)
			local toSiteHeading = mist.utils.toDegree(mist.utils.getHeadingPoints(munitionContact:getPosition().p, unit:getPosition().p))
			local aspect = self:calculateAspectInDegrees(munitionContact:getMagneticHeading(), toSiteHeading)
			if aspect < SkynetIADSAbstractRadarElement.MUNITION_TO_SAM_ASPECT or distanceMeters <= 3000 then
				headingTowardSite = true
				break
			end
		end
	end
	if headingTowardSite then
		local pdWoken = self:pointDefencesGoLiveForMunition(munitionContact, speedKT)
		if pdWoken or self:isMunitionWithinAnyPointDefenceWakeRange(munitionContact, speedKT) then
			self:addObjectIdentifiedAsIncomingMunition(munitionContact)
			if pdWoken and self.iads:getDebugSettings().harmDefence then
				local munitionName = (munitionContact.getRawTypeName and munitionContact:getRawTypeName()) or munitionContact:getTypeName()
				self.iads:printOutputToLog("POINT DEFENCES GOING LIVE FOR INCOMING MUNITION: "..self:getDCSName().." | MUNITION: "..tostring(munitionName))
			end
		end
	end
end

function SkynetIADSAbstractElement:addObjectIdentifiedAsHARM(harmContact)
	self:insertToTableIfNotAlreadyAdded(self.objectsIdentifiedAsHarms, harmContact)
end

function SkynetIADSAbstractRadarElement:addObjectIdentifiedAsIncomingMunition(munitionContact)
	self:insertToTableIfNotAlreadyAdded(self.objectsIdentifiedAsIncomingMunitions, munitionContact)
end

function SkynetIADSAbstractRadarElement:getNumberOfObjectsIdentifiedAsIncomingMunitions()
	return #self.objectsIdentifiedAsIncomingMunitions
end

function SkynetIADSAbstractRadarElement:calculateAspectInDegrees(harmHeading, harmToSAMHeading)
		local aspect = harmHeading - harmToSAMHeading
		if ( aspect < 0 ) then
			aspect = -1 * aspect
		end
		if aspect > 180 then
			aspect = 360 - aspect
		end
		return mist.utils.round(aspect)
end

function SkynetIADSAbstractRadarElement:getNumberOfObjectsItentifiedAsHARMS()
	return #self.objectsIdentifiedAsHarms
end

function SkynetIADSAbstractRadarElement:cleanUpOldObjectsIdentifiedAsHARMS()
	local hadActiveMunitions = (#self.objectsIdentifiedAsHarms > 0) or (#self.objectsIdentifiedAsIncomingMunitions > 0)
	local isDefending = self:isDefendingHARM()
	local newHARMS = {}
	for i = 1, #self.objectsIdentifiedAsHarms do
		local harmContact = self.objectsIdentifiedAsHarms[i]
		local harmAlive = (not harmContact.isExist or harmContact:isExist())
		if harmAlive and (isDefending or harmContact:getAge() < self.objectsIdentifiedAsHarmsMaxTargetAge) then
			table.insert(newHARMS, harmContact)
		end
	end
	local newMunitions = {}
	for i = 1, #self.objectsIdentifiedAsIncomingMunitions do
		local munitionContact = self.objectsIdentifiedAsIncomingMunitions[i]
		if self:isIncomingMunitionStillThreatening(munitionContact) then
			table.insert(newMunitions, munitionContact)
		end
	end
	self.objectsIdentifiedAsHarms = newHARMS
	self.objectsIdentifiedAsIncomingMunitions = newMunitions
	-- If parent is dark defending HARMs and external radar tracking is lost (e.g., co-evasion, destruction, terrain mask), wake PDs
	if isDefending and #self.pointDefences > 0 and #newHARMS > 0 then
		if not self:areAllTrackedHARMsCoveredByOtherActiveRadars() then
			self:pointDefencesGoLive()
		end
	end
	--stop point defences acting as ew (always on) only when previously tracked munitions have all cleared
	if (#newHARMS == 0 and #newMunitions == 0 and hadActiveMunitions) then
		self:pointDefencesStopActingAsEW()
	end
end


function SkynetIADSAbstractRadarElement.evaluateIfTargetsContainHARMs(self)

	--if an emitter dies the SAM site being jammed will revert back to normal operation:
	if self.lastJammerUpdate > 0 and ( timer:getTime() - self.lastJammerUpdate ) > 10 then
		self:jam(0)
		self.lastJammerUpdate = 0
	end

	-- Restore OPEN_FIRE cleanly once an external SOMON EW jammer lease expires
	self:syncExternalJammerROE()
	
	--we use the regular interval of this method to update to other states: 
	self:updateMissilesInFlight()	
	self:cleanUpOldObjectsIdentifiedAsHARMS()
end

end

do
--this class is currently used for AWACS and Ships, at a latter date a separate class for ships could be created, currently not needed
SkynetIADSAWACSRadar = {}
SkynetIADSAWACSRadar = inheritsFrom(SkynetIADSAbstractRadarElement)

function SkynetIADSAWACSRadar:create(radarUnit, iads)
	local instance = self:superClass():create(radarUnit, iads)
	setmetatable(instance, self)
	self.__index = self
	instance.lastUpdatePosition = nil
	instance.natoName = radarUnit:getTypeName()
	return instance
end

function SkynetIADSAWACSRadar:setupElements()
	local unit = self:getDCSRepresentation()
	local radar = SkynetIADSSAMSearchRadar:create(unit)
	radar:setupRangeData()
	table.insert(self.searchRadars, radar)
end


-- AWACs will not scan for HARMS
function SkynetIADSAWACSRadar:scanForHarms()
	
end

function SkynetIADSAWACSRadar:getMaxAllowedMovementForAutonomousUpdateInNM()
	--local radarRange = mist.utils.metersToNM(self.searchRadars[1]:getMaxRangeFindingTarget())
	--return mist.utils.round(radarRange / 10)
	--fixed to 10 nm miles to better fit small SAM sites
	return 10
end

function SkynetIADSAWACSRadar:isUpdateOfAutonomousStateOfSAMSitesRequired()
	local isUpdateRequired = self:getDistanceTraveledSinceLastUpdate() > self:getMaxAllowedMovementForAutonomousUpdateInNM()
	if isUpdateRequired then
		self.lastUpdatePosition = nil
	end
	return isUpdateRequired
end

function SkynetIADSAWACSRadar:getDistanceTraveledSinceLastUpdate()
	local currentPosition = nil
	if self.lastUpdatePosition == nil and self:getDCSRepresentation():isExist() then
		self.lastUpdatePosition = self:getDCSRepresentation():getPosition().p
	end
	if self:getDCSRepresentation():isExist() then
		currentPosition = self:getDCSRepresentation():getPosition().p
	end
	return mist.utils.round(mist.utils.metersToNM(self:getDistanceToUnit(self.lastUpdatePosition, currentPosition)))
end

end


do
SkynetIADSCommandCenter = {}
SkynetIADSCommandCenter = inheritsFrom(SkynetIADSAbstractRadarElement)

function SkynetIADSCommandCenter:create(commandCenter, iads)
	local instance = self:superClass():create(commandCenter, iads)
	setmetatable(instance, self)
	self.__index = self
	instance.natoName = "COMMAND CENTER"
	return instance
end

function SkynetIADSCommandCenter:goDark()

end

function SkynetIADSCommandCenter:goLive()

end

end

do

SkynetIADSContact = {}
SkynetIADSContact = inheritsFrom(SkynetIADSAbstractDCSObjectWrapper)

SkynetIADSContact.CLIMB = "CLIMB"
SkynetIADSContact.DESCEND = "DESCEND"

SkynetIADSContact.HARM = "HARM"
SkynetIADSContact.NOT_HARM = "NOT_HARM"
SkynetIADSContact.HARM_UNKNOWN = "HARM_UNKNOWN"

function SkynetIADSContact:create(dcsRadarTarget, abstractRadarElementDetected)
	local instance = self:superClass():create(dcsRadarTarget.object)
	setmetatable(instance, self)
	self.__index = self
	instance.abstractRadarElementsDetected = {}
	table.insert(instance.abstractRadarElementsDetected, abstractRadarElementDetected)
	instance.firstContactTime = timer.getAbsTime()
	instance.lastTimeSeen = 0
	instance.dcsRadarTarget = dcsRadarTarget
	instance.position = instance:getDCSRepresentation():getPosition()
	instance.numOfTimesRefreshed = 0
	instance.speed = 0
	instance.harmState = SkynetIADSContact.HARM_UNKNOWN
	instance.simpleAltitudeProfile = {}
	instance._tickCacheActive = false
	instance._tickDesc = nil
	instance._tickCategory = nil
	instance._tickHeading = nil
	instance._tickExist = nil
	return instance
end

function SkynetIADSContact:beginTickCache()
	self._tickCacheActive = true
	self._tickDesc = nil
	self._tickCategory = nil
	self._tickHeading = nil
	self._tickExist = nil
end

function SkynetIADSContact:endTickCache()
	self._tickCacheActive = false
	self._tickDesc = nil
	self._tickCategory = nil
	self._tickHeading = nil
	self._tickExist = nil
end

function SkynetIADSContact:isExist()
	if self._tickCacheActive then
		if self._tickExist == nil then
			self._tickExist = SkynetIADSAbstractDCSObjectWrapper.isExist(self)
		end
		return self._tickExist
	end
	return SkynetIADSAbstractDCSObjectWrapper.isExist(self)
end

function SkynetIADSContact:setHARMState(state)
	self.harmState = state
end

function SkynetIADSContact:getHARMState()
	return self.harmState
end

function SkynetIADSContact:isIdentifiedAsHARM()
	return self.harmState == SkynetIADSContact.HARM
end

function SkynetIADSContact:isHARMStateUnknown()
	return self.harmState == SkynetIADSContact.HARM_UNKNOWN
end

function SkynetIADSContact:getMagneticHeading()
	if self._tickCacheActive and self._tickHeading ~= nil then
		return self._tickHeading
	end
	local heading = -1
	if self:isExist() then
		if self._tickCacheActive and self.position and self.position.x then
			local hRad = math.atan2(self.position.x.z, self.position.x.x)
			if hRad < 0 then
				hRad = hRad + 2 * math.pi
			end
			heading = mist.utils.round(mist.utils.toDegree(hRad))
		else
			heading = mist.utils.round(mist.utils.toDegree(mist.getHeading(self:getDCSRepresentation())))
		end
	end
	if self._tickCacheActive then
		self._tickHeading = heading
	end
	return heading
end

function SkynetIADSContact:getAbstractRadarElementsDetected()
	return self.abstractRadarElementsDetected
end

function SkynetIADSContact:addAbstractRadarElementDetected(radar)
	self:insertToTableIfNotAlreadyAdded(self.abstractRadarElementsDetected, radar)
end

function SkynetIADSContact:isTypeKnown()
	return self.dcsRadarTarget.type
end

function SkynetIADSContact:isDistanceKnown()
	return self.dcsRadarTarget.distance
end

function SkynetIADSContact:getObjectCategory()
	if self._tickCacheActive and self._tickCategory ~= nil then
		if self._tickCategory == false then
			return nil
		end
		return self._tickCategory
	end
	local cat = nil
	local dcsObject = self:getDCSRepresentation()
	if dcsObject ~= nil and self:isExist() and dcsObject.getCategory then
		cat = dcsObject:getCategory()
	end
	if self._tickCacheActive then
		self._tickCategory = (cat ~= nil) and cat or false
	end
	return cat
end

function SkynetIADSContact:isWeapon()
	return Object ~= nil and Object.Category ~= nil and self:getObjectCategory() == Object.Category.WEAPON
end

function SkynetIADSContact:isUnit()
	return Object ~= nil and Object.Category ~= nil and self:getObjectCategory() == Object.Category.UNIT
end

function SkynetIADSContact:getRawTypeName()
	if self.typeName ~= nil and string.len(self.typeName) > 0 then
		return self.typeName
	end
	local desc = self:getDesc()
	if desc and desc.typeName then
		return desc.typeName
	end
	return ""
end

function SkynetIADSContact:isDecoy()
	if not self:isWeapon() then
		return false
	end
	local rawType = string.upper(self:getRawTypeName())
	if string.find(rawType, "ADM_141", 1, true)
		or string.find(rawType, "ADM-141", 1, true)
		or string.find(rawType, "ADM_160", 1, true)
		or string.find(rawType, "ADM-160", 1, true)
		or string.find(rawType, "MALD", 1, true)
		or string.find(rawType, "TALD", 1, true) then
		return true
	end
	local desc = self:getDesc()
	if desc and desc.displayName then
		local display = string.upper(desc.displayName)
		if string.find(display, "MALD", 1, true) or string.find(display, "TALD", 1, true) then
			return true
		end
	end
	return false
end

function SkynetIADSContact:getTypeName()
	if self:isIdentifiedAsHARM() then
		return SkynetIADSContact.HARM
	end
	if self:getDCSRepresentation() ~= nil then
		local category = self:getObjectCategory()
		if category == Object.Category.UNIT then
			return self.typeName
		end
	end
	return "UNKNOWN"
end

function SkynetIADSContact:getPosition()
	return self.position
end

function SkynetIADSContact:getGroundSpeedInKnots(decimals)
	if decimals == nil then
		decimals = 2
	end
	return mist.utils.round(self.speed, decimals)
end

function SkynetIADSContact:getHeightInFeetMSL()
	if self:isExist() then
		local pos = (self._tickCacheActive and self.position) or self:getDCSRepresentation():getPosition()
		if pos and pos.p then
			return mist.utils.round(mist.utils.metersToFeet(pos.p.y), 0)
		end
	end
	return 0
end

function SkynetIADSContact:getDesc()
	if self._tickCacheActive and self._tickDesc ~= nil then
		return self._tickDesc
	end
	local desc = {}
	if self:isExist() then
		desc = self:getDCSRepresentation():getDesc() or {}
	end
	if self._tickCacheActive then
		self._tickDesc = desc
	end
	return desc
end

function SkynetIADSContact:getNumberOfTimesHitByRadar()
	return self.numOfTimesRefreshed
end

function SkynetIADSContact:refresh()
	if self:isExist() then
		local timeDelta = (timer.getAbsTime() - self.lastTimeSeen)
		if timeDelta > 0 then
			self.numOfTimesRefreshed = self.numOfTimesRefreshed + 1
			local newPos = self:getDCSRepresentation():getPosition()
			local distance = mist.utils.metersToNM(mist.utils.get2DDist(self.position.p, newPos.p))
			local hours = timeDelta / 3600
			self.speed = (distance / hours)
			self:updateSimpleAltitudeProfile(newPos.p.y)
			self.position = newPos
		end
	end
	self.lastTimeSeen = timer.getAbsTime()
end

function SkynetIADSContact:updateSimpleAltitudeProfile(currentAltitude)
	if currentAltitude == nil then
		currentAltitude = self:getDCSRepresentation():getPosition().p.y
	end
	
	local previousPath = ""
	if #self.simpleAltitudeProfile > 0 then
		previousPath = self.simpleAltitudeProfile[#self.simpleAltitudeProfile]
	end
	
	if self.position.p.y > currentAltitude and previousPath ~= SkynetIADSContact.DESCEND then
		table.insert(self.simpleAltitudeProfile, SkynetIADSContact.DESCEND)
	elseif self.position.p.y < currentAltitude and previousPath ~= SkynetIADSContact.CLIMB then
		table.insert(self.simpleAltitudeProfile, SkynetIADSContact.CLIMB)
	end
end

function SkynetIADSContact:getSimpleAltitudeProfile()
	return self.simpleAltitudeProfile
end

function SkynetIADSContact:getAge()
	return mist.utils.round(timer.getAbsTime() - self.lastTimeSeen)
end

end


do

SkynetIADSEWRadar = {}
SkynetIADSEWRadar = inheritsFrom(SkynetIADSAbstractRadarElement)

function SkynetIADSEWRadar:create(radarUnit, iads)
	local instance = self:superClass():create(radarUnit, iads)
	setmetatable(instance, self)
	self.__index = self
	instance.autonomousBehaviour = SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK
	return instance
end

function SkynetIADSEWRadar:setupElements()
	local unit = self:getDCSRepresentation()
	local unitType = unit:getTypeName()
	self.searchRadars = {}

	local bestTypeName = nil
	local bestDataType = nil
	local bestUnitData = nil
	local bestIsEwr = false
	local bestHarmChance = -1

	for typeName, dataType in pairs(SkynetIADS.database) do
		local unitData = type(dataType['searchRadar']) == 'table' and dataType['searchRadar'] or nil
		if unitData and unitData[unitType] ~= nil then
			local isEwr = (dataType['type'] == 'ewr')
			local harmChance = dataType['harm_detection_chance'] or 0
			local better = false
			if bestTypeName == nil then
				better = true
			elseif isEwr ~= bestIsEwr then
				better = isEwr
			elseif harmChance ~= bestHarmChance then
				better = harmChance > bestHarmChance
			elseif typeName < bestTypeName then
				better = true
			end
			if better then
				bestTypeName = typeName
				bestDataType = dataType
				bestUnitData = unitData
				bestIsEwr = isEwr
				bestHarmChance = harmChance
			end
		end
	end

	if bestDataType ~= nil then
		self:buildSingleUnit(unit, SkynetIADSSAMSearchRadar, self.searchRadars, bestUnitData)
		if #self.searchRadars > 0 then
			local harmDetection = bestDataType['harm_detection_chance']
			self:setHARMDetectionChance(harmDetection)
			if type(bestUnitData[unitType]) == 'table' and bestUnitData[unitType]['name'] then
				local natoName = bestUnitData[unitType]['name']['NATO']
				self:buildNatoName(natoName)
			end
		end
	end
end

--an Early Warning Radar has simplified check to determine if its autonomous or not
function SkynetIADSEWRadar:setToCorrectAutonomousState()
	if self:hasWorkingPowerSource() == false then
		self:goDark()
		return
	end
	if self:hasActiveConnectionNode() and self:hasWorkingPowerSource() and self.iads:isCommandCenterUsable() then
		self:resetAutonomousState()
		self:goLive()
	end
	if self:hasActiveConnectionNode() == false or self.iads:isCommandCenterUsable() == false then
		self:goAutonomous()
	end
end

end

do

SkynetIADSJammer = {}
SkynetIADSJammer.__index = SkynetIADSJammer

function SkynetIADSJammer:create(emitter, iads)
	local jammer = {}
	setmetatable(jammer, SkynetIADSJammer)
	jammer.radioMenu = nil
	jammer.emitter = emitter
	jammer.jammerTaskID = nil
	jammer.iads = {iads}
	jammer.maximumEffectiveDistanceNM = 200
	--jammer probability settings are stored here, visualisation, see: https://docs.google.com/spreadsheets/d/16rnaU49ZpOczPEsdGJ6nfD0SLPxYLEYKmmo4i2Vfoe0/edit#gid=0
	jammer.jammerTable = {
		['SA-2'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.4 ^ distanceNauticalMiles ) + 90 end,
			['canjam'] = true,
		},
		['SA-3'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.4 ^ distanceNauticalMiles ) + 80 end,
			['canjam'] = true,
		},
		['SA-6'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.4 ^ distanceNauticalMiles ) + 23 end,
			['canjam'] = true,
		},
		['SA-8'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.35 ^ distanceNauticalMiles ) + 30 end,
			['canjam'] = true,
		},
		['SA-10'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.07 ^ (distanceNauticalMiles / 1.13) ) + 5 end,
			['canjam'] = true,
		},
		['SA-11'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.25 ^ distanceNauticalMiles ) + 15 end,
			['canjam'] = true,
		},
		['SA-15'] = {
			['function'] = function(distanceNauticalMiles) return ( 1.15 ^ distanceNauticalMiles ) + 5 end,
			['canjam'] = true,
		},
	}
	return jammer
end

function SkynetIADSJammer:masterArmOn()
	self:masterArmSafe()
	self.jammerTaskID = mist.scheduleFunction(SkynetIADSJammer.runCycle, {self}, 1, 10)
end

function SkynetIADSJammer:addFunction(natoName, jammerFunction)
	self.jammerTable[natoName] = {
		['function'] = jammerFunction,
		['canjam'] = true
	}
end

function SkynetIADSJammer:setMaximumEffectiveDistance(distance)
	self.maximumEffectiveDistanceNM = distance
end

function SkynetIADSJammer:disableFor(natoName)
	self.jammerTable[natoName]['canjam'] = false
end

function SkynetIADSJammer:isKnownRadarEmitter(natoName)
	local isActive = false
	for unitName, unit in pairs(self.jammerTable) do
		if unitName == natoName and unit['canjam'] == true then
			isActive = true
		end
	end
	return isActive
end

function SkynetIADSJammer:addIADS(iads)
	table.insert(self.iads, iads)
end

function SkynetIADSJammer:getSuccessProbability(distanceNauticalMiles, natoName)
	local probability = 0
	local jammerSettings = self.jammerTable[natoName]
	if jammerSettings ~= nil then
		probability = jammerSettings['function'](distanceNauticalMiles)
	end
	return probability
end

function SkynetIADSJammer:getDistanceNMToRadarUnit(radarUnit)
	return mist.utils.metersToNM(mist.utils.get3DDist(self.emitter:getPosition().p, radarUnit:getPosition().p))
end

function SkynetIADSJammer.runCycle(self)

	if self.emitter:isExist() == false then
		self:masterArmSafe()
		return
	end

	for i = 1, #self.iads do
		local iads = self.iads[i]
		local samSites = iads:getActiveSAMSites()	
		for j = 1, #samSites do
			local samSite = samSites[j]
			local radars = samSite:getRadars()
			local hasLOS = false
			local distance = 0
			local natoName = samSite:getNatoName()
			for l = 1, #radars do
				local radar = radars[l]
				distance = self:getDistanceNMToRadarUnit(radar)
				-- I try to emulate the system as it would work in real life, so a jammer can only jam a SAM site if has line of sight to at least one radar in the group
				if self:isKnownRadarEmitter(natoName) and self:hasLineOfSightToRadar(radar) and distance <= self.maximumEffectiveDistanceNM then
					if iads:getDebugSettings().jammerProbability then
						iads:printOutput("JAMMER: Distance: "..distance)
					end
					samSite:jam(self:getSuccessProbability(distance, natoName))
				end
			end
		end
	end
end

function SkynetIADSJammer:hasLineOfSightToRadar(radar)
	local radarPos = radar:getPosition().p
	--lift the radar 30 meters off the ground, some 3d models are dug in to the ground, creating issues in calculating LOS
	radarPos.y = radarPos.y + 30
	return land.isVisible(radarPos, self.emitter:getPosition().p) 
end

function SkynetIADSJammer:masterArmSafe()
	mist.removeFunction(self.jammerTaskID)
end

--TODO: Remove Menu when emitter dies:
function SkynetIADSJammer:addRadioMenu()
	self.radioMenu = missionCommands.addSubMenu('Jammer: '..self.emitter:getName())
	missionCommands.addCommand('Master Arm On', self.radioMenu, SkynetIADSJammer.updateMasterArm, {self = self, option = 'masterArmOn'})
	missionCommands.addCommand('Master Arm Safe', self.radioMenu, SkynetIADSJammer.updateMasterArm, {self = self, option = 'masterArmSafe'})
end

function SkynetIADSJammer.updateMasterArm(params)
	local option = params.option
	local self = params.self
	if option == 'masterArmOn' then
		self:masterArmOn()
	elseif option == 'masterArmSafe' then
		self:masterArmSafe()
	end
end

function SkynetIADSJammer:removeRadioMenu()
	missionCommands.removeItem(self.radioMenu)
end

end

do

SkynetIADSSAMSearchRadar = {}
SkynetIADSSAMSearchRadar = inheritsFrom(SkynetIADSAbstractDCSObjectWrapper)

function SkynetIADSSAMSearchRadar:create(unit)
	local instance = self:superClass():create(unit)
	setmetatable(instance, self)
	self.__index = self
	instance.firingRangePercent = 100
	instance.maximumRange = 0
	instance.fallbackRange = 0
	instance.initialNumberOfMissiles = 0
	instance.remainingNumberOfMissiles = 0
	instance.initialNumberOfShells = 0
	instance.remainingNumberOfShells = 0
	instance.triedSensors = 0
	return instance
end

function SkynetIADSSAMSearchRadar:setFallbackRange(range)
	if range and range > 0 then
		self.fallbackRange = range
	end
end

function SkynetIADSSAMSearchRadar:getFallbackRange()
	return self.fallbackRange
end

--override in subclasses to match different datastructure of getSensors()
function SkynetIADSSAMSearchRadar:setupRangeData()
	if self:isExist() then
		local data = self:getDCSRepresentation():getSensors()
		local maxRadarRange = 0
		if data ~= nil then
			for _, subEntries in pairs(data) do
				if type(subEntries) == "table" then
					for _, sensorInformation in pairs(subEntries) do
						-- some sam sites have IR and passive EWR detection, we are just interested in the radar data
						-- take math.max() across all radars so multi-radar warships keep their long-range air-search radar
						if type(sensorInformation) == "table" and sensorInformation.type == Unit.SensorType.RADAR and sensorInformation['detectionDistanceAir'] then
							local air = sensorInformation['detectionDistanceAir']
							local upperHemisphere = (air['upperHemisphere'] and air['upperHemisphere']['headOn']) or 0
							local lowerHemisphere = (air['lowerHemisphere'] and air['lowerHemisphere']['headOn']) or 0
							maxRadarRange = math.max(maxRadarRange, upperHemisphere, lowerHemisphere)
						end
					end
				end
			end
		end
		if maxRadarRange > 0 then
			self.maximumRange = math.max(self.maximumRange, maxRadarRange)
		end
		if self.fallbackRange and self.fallbackRange > 0 then
			self.maximumRange = math.max(self.maximumRange, self.fallbackRange)
		end
		if self.maximumRange == 0 and self.triedSensors <= 2 then
			--this is to prevent infinite calls between launcher and search radar
			self.triedSensors = self.triedSensors + 1
			--the SA-13 and EO/IR-only SHORADs do not have radar sensor data, so fall back to launcher range
			SkynetIADSSAMLauncher.setupRangeData(self)
		end
	end
end

function SkynetIADSSAMSearchRadar:getMaxRangeFindingTarget()
	return self.maximumRange
end

function SkynetIADSSAMSearchRadar:isRadarWorking()
	-- the ammo check is for the SA-13 which does not return any sensor data,
	-- and maximumRange > 0 covers units using DB fallback_range (e.g. HDS EWRs whose getSensors() returns nil)
	return (self:isExist() == true and ( self:getDCSRepresentation():getSensors() ~= nil or self:getDCSRepresentation():getAmmo() ~= nil or self.maximumRange > 0 ) )
end

function SkynetIADSSAMSearchRadar:setFiringRangePercent(percent)
	self.firingRangePercent = percent
end

function SkynetIADSSAMSearchRadar:getDistance(target)
	return mist.utils.get2DDist(target:getPosition().p, self:getDCSRepresentation():getPosition().p)
end

function SkynetIADSSAMSearchRadar:getHeight(target)
	local radarElevation = self:getDCSRepresentation():getPosition().p.y
	local targetElevation = target:getPosition().p.y
	return math.abs(targetElevation - radarElevation)
end

function SkynetIADSSAMSearchRadar:isInHorizontalRange(target)
	return (self:getMaxRangeFindingTarget() / 100 * self.firingRangePercent) >= self:getDistance(target)
end

function SkynetIADSSAMSearchRadar:isInRange(target)
	if self:isExist() == false then
		return false
	end
	return self:isInHorizontalRange(target)
end

end


do

SkynetIADSSamSite = {}
SkynetIADSSamSite = inheritsFrom(SkynetIADSAbstractRadarElement)

SkynetIADSSamSite.MOBILE_PHASE_HIDE = 1
SkynetIADSSamSite.MOBILE_PHASE_SHOOT = 2
SkynetIADSSamSite.MOBILE_PHASE_SCOOT = 3

function SkynetIADSSamSite:create(samGroup, iads)
	local sam = self:superClass():create(samGroup, iads)
	setmetatable(sam, self)
	self.__index = self
	sam.targetsInRange = false
	sam.goLiveConstraints = {}
	sam.actMobile = false
	sam.mobilePhase = SkynetIADSSamSite.MOBILE_PHASE_HIDE
	sam.mobilePhaseBeginTime = 0
	sam.mobileSiteZone = nil
	sam.mobileScootZones = nil
	sam.mobilePhaseEvaluateTaskID = nil
	sam.mobilePhaseEmissionTimeMax = 60*3
	sam.mobileScootDistanceMin = 1000
	sam.mobileScootDistanceMax = 2000
	return sam
end

function SkynetIADSSamSite:addGoLiveConstraint(constraintName, constraint)
	self.goLiveConstraints[constraintName] = constraint
end

function SkynetIADSAbstractRadarElement:areGoLiveConstraintsSatisfied(contact)
	for constraintName, constraint in pairs(self.goLiveConstraints) do
		if ( constraint(contact) ~= true ) then
			return false
		end
	end
	return true
end

function SkynetIADSAbstractRadarElement:removeGoLiveConstraint(constraintName)
	local constraints = {}
	for cName, constraint in pairs(self.goLiveConstraints) do
		if cName ~= constraintName then
			constraints[cName] = constraint
		end
	end
	self.goLiveConstraints = constraints
end

function SkynetIADSAbstractRadarElement:getGoLiveConstraints()
	return self.goLiveConstraints
end

function SkynetIADSAbstractRadarElement:removeGoLiveConstraint(constraintName)
	local constraints = {}
	for cName, constraint in pairs(self.goLiveConstraints) do
		if cName ~= constraintName then
			constraints[cName] = constraint
		end
	end
	self.goLiveConstraints = constraints
end

function SkynetIADSSamSite:isDestroyed()
	local isDestroyed = true
	for i = 1, #self.launchers do
		local launcher = self.launchers[i]
		if launcher:isExist() == true then
			isDestroyed = false
		end
	end
	local radars = self:getRadars()
	for i = 1, #radars do
		local radar = radars[i]
		if radar:isExist() == true then
			isDestroyed = false
		end
	end	
	return isDestroyed
end

function SkynetIADSSamSite:targetCycleUpdateStart()
	self.targetsInRange = false
end

function SkynetIADSSamSite:targetCycleUpdateEnd()
	if self:isAutonomousDark() then
		self:goDark()
	elseif self.targetsInRange == false and self.actAsEW == false and self:getAutonomousState() == false then
		self:goDark()
	end
end

function SkynetIADSSamSite:informOfContact(contact)
	local isNonDecoyWeapon = (contact.isWeapon and contact:isWeapon()) and not (contact.isDecoy and contact:isDecoy())
	local allowedToEngageContact = (contact:isIdentifiedAsHARM() == false and (not isNonDecoyWeapon or self:getCanEngageAirWeapons() == true))
		or (contact:isIdentifiedAsHARM() == true and self:getCanEngageHARM() == true)
	-- we make sure isTargetInRange (expensive call) is only triggered if no previous calls to this method resulted in targets in range
	if ( self.targetsInRange == false and allowedToEngageContact and self:areGoLiveConstraintsSatisfied(contact) == true and self:isTargetInRange(contact) ) then
		self:goLive()
		self.targetsInRange = true

		local grp = self:getDCSRepresentation()
		if grp and grp:isExist() then
			for i, unit in pairs(grp:getUnits()) do
				if unit and unit:isExist() then
					unit:getController():knowTarget(contact:getDCSRepresentation())
				end
			end
		end
	end
end

function SkynetIADSSamSite:isRelocating()
	return self.actMobile == true and self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_SCOOT and not self.dataBaseSupportedTypesCanFireOnMarch
end

function SkynetIADSSamSite:getActMobile()
	return self.actMobile
end

function SkynetIADSSamSite:setActMobile(enable, emissionTimeMax, scootDistanceMin, scootDistanceMax, scootZones)
	local normalizedEnable = SkynetIADSAbstractRadarElement.normalizeBoolean(enable)
	if normalizedEnable ~= nil then
		enable = normalizedEnable
	end
	if emissionTimeMax then self.mobilePhaseEmissionTimeMax = emissionTimeMax end
	if scootDistanceMin then self.mobileScootDistanceMin = scootDistanceMin end
	if scootDistanceMax then self.mobileScootDistanceMax = scootDistanceMax end
	self:setMobileScootZones(scootZones)

	if not self.actMobile and enable then
		self.actMobile = true
		local startTime = (self.iads and self.iads.getNextHarmScanStartTime and self.iads:getNextHarmScanStartTime(5)) or 1
		self.mobilePhaseEvaluateTaskID = mist.scheduleFunction(SkynetIADSSamSite.evaluateMobilePhase,{self},startTime, 5)
	elseif self.actMobile and not enable then
		self.actMobile = false
	end
	return self
end

function SkynetIADSSamSite:setMobileScootZones(triggerZoneNameTable)
	self.mobileScootZones = triggerZoneNameTable
end

function SkynetIADSSamSite:relocateNow(newSiteZone)
	if self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_HIDE
	or self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_SHOOT then
		self.mobilePhase = SkynetIADSSamSite.MOBILE_PHASE_SCOOT
		self.mobilePhaseBeginTime = timer.getTime()
		if not self.dataBaseSupportedTypesCanFireOnMarch then
			self:goDark()
			self:addGoLiveConstraint("relocating",function () return false end)
			if self:isGroundUnit() and self:isDestroyed() == false then
				local cont = self:getController()
				if cont then
					cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ALARM_STATE, SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_GREEN)
					cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ROE, SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_WEAPON_HOLD)
				end
			end
		end

		if self.mobilePhaseEvaluateTaskID ~= nil then
			mist.removeFunction(self.mobilePhaseEvaluateTaskID)
		end
		self.mobilePhaseEvaluateTaskID = mist.scheduleFunction(SkynetIADSSamSite.evaluateMobilePhase,{self},timer.getTime() + 1,5)
	end
	self.mobileSiteZone = newSiteZone

	local formation
	local ignoreRoads
	if land.getSurfaceType({x = self.mobileSiteZone.point.x,y = self.mobileSiteZone.point.z}) == land.SurfaceType.ROAD then
		formation = "On road"
		ignoreRoads = false
	else
		formation = "Diamond"
		ignoreRoads = true
	end

	local mistZone = {}
	mistZone.point = self.mobileSiteZone.point
	mistZone.radius = 1
	mist.groupToRandomZone(self:getDCSRepresentation(), mistZone, formation, nil, 80, ignoreRoads)

	for i = 1, #self.pointDefences do
		if self.pointDefences[i]:getActMobile() then
			self.pointDefences[i]:relocateNow(newSiteZone)
		end
	end
end

function SkynetIADSSamSite:selectNewLocation()
	local newZone
	if self.mobileScootZones == nil then
		local currentPosition = mist.getLeadPos(self:getDCSRepresentation())
		local vec2Rand

		for i = 1, 10 do
			vec2Rand = mist.getRandPointInCircle(currentPosition,self.mobileScootDistanceMax, self.mobileScootDistanceMin)

			if i <= 5 then
				local vec2Road = {}
				local distance
				vec2Road.x, vec2Road.y = land.getClosestPointOnRoads("roads",vec2Rand.x,vec2Rand.y)
				distance = mist.utils.get2DDist(currentPosition, vec2Road)
				if distance < self.mobileScootDistanceMax and distance > self.mobileScootDistanceMin then
					vec2Rand = vec2Road
				end
			end

			local surfaceType = land.getSurfaceType(vec2Rand)
			if (surfaceType == land.SurfaceType.LAND or surfaceType == land.SurfaceType.ROAD) and mist.terrainHeightDiff(vec2Rand,50) < 5 then
				break
			end
		end

		newZone = {}
		newZone.radius = 50
		newZone.point = {x = vec2Rand.x, y = land.getHeight(vec2Rand), z = vec2Rand.y}
	else
		local currentPosition = mist.getLeadPos(self:getDCSRepresentation())
		for i = 1, 10 do
			newZone = mist.DBs.zonesByName[self.mobileScootZones[math.random(1, #self.mobileScootZones)]]
			local distance = mist.utils.get3DDist(currentPosition, newZone.point)
			if distance > self.mobileScootDistanceMin and distance < self.mobileScootDistanceMax then
				break
			end
		end
	end

	return newZone
end

function SkynetIADSSamSite.evaluateMobilePhase(self)
	if self:isDestroyed() then
		if self.mobilePhaseEvaluateTaskID ~= nil then
			mist.removeFunction(self.mobilePhaseEvaluateTaskID)
			self.mobilePhaseEvaluateTaskID = nil
		end
		return
	end

	if self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_HIDE and self.goLiveTime > 0 then
		self.mobilePhase = SkynetIADSSamSite.MOBILE_PHASE_SHOOT
		self.mobilePhaseBeginTime = self.goLiveTime
		if self.mobilePhaseEvaluateTaskID ~= nil then
			mist.removeFunction(self.mobilePhaseEvaluateTaskID)
		end
		self.mobilePhaseEvaluateTaskID = mist.scheduleFunction(SkynetIADSSamSite.evaluateMobilePhase,{self},self.mobilePhaseBeginTime + self.mobilePhaseEmissionTimeMax,5)
	elseif self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_SHOOT and not self:hasMissilesInFlight() and not self:getIsAPointDefence() and self:getAutonomousState() == false then
		self:relocateNow(self:selectNewLocation())
	elseif self.mobilePhase == SkynetIADSSamSite.MOBILE_PHASE_SCOOT then
		if mist.utils.get2DDist(mist.getLeadPos(self:getDCSRepresentation()), self.mobileSiteZone.point) < self.mobileSiteZone.radius
		or (self:getAutonomousState() == true and self:getAutonomousBehaviour() == SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DCS_AI) then
			self.mobilePhase = SkynetIADSSamSite.MOBILE_PHASE_HIDE
			self.mobilePhaseBeginTime = timer.getTime()
			self.goLiveTime = 0
			if not self.dataBaseSupportedTypesCanFireOnMarch then
				self:removeGoLiveConstraint("relocating")
				if self:isGroundUnit() and self:isDestroyed() == false then
					local cont = self:getController()
					if cont then
						cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ALARM_STATE, SkynetIADSAbstractRadarElement.GROUND_VAL_ALARM_RED)
						if not self:isJammedByExternalEW() then
							cont:setOption(SkynetIADSAbstractRadarElement.GROUND_OPT_ROE, SkynetIADSAbstractRadarElement.GROUND_VAL_ROE_OPEN_FIRE)
							self.roeDeferredByExternalJam = false
						else
							self.roeDeferredByExternalJam = true
						end
					end
				end
			end

			for i=1, #self.parentRadars do
				for c=1, #self.parentRadars[i].childRadars do
					if self.parentRadars[i].childRadars[c] == self then
						table.remove(self.parentRadars[i].childRadars, c)
						break
					end
				end
			end
			self:clearParentRadars()
			self:clearChildRadars()
			self.iads:buildRadarCoverageForSAMSite(self)
			self:informChildrenOfStateChange()
		end
	end
end

end

do

SkynetIADSSAMTrackingRadar = {}
SkynetIADSSAMTrackingRadar = inheritsFrom(SkynetIADSSAMSearchRadar)

function SkynetIADSSAMTrackingRadar:create(unit)
	local instance = self:superClass():create(unit)
	setmetatable(instance, self)
	self.__index = self
	return instance
end

end

do

SkynetIADSSAMLauncher = {}
SkynetIADSSAMLauncher = inheritsFrom(SkynetIADSSAMSearchRadar)

-- Reconcile cached ammo against DCS C++ getAmmo() every 30s to catch warehouse rearming
-- without hammering unit:getAmmo() twice every 2s during HARM scans.
SkynetIADSSAMLauncher.AMMO_RECONCILE_INTERVAL_SECONDS = 30

function SkynetIADSSAMLauncher:create(unit)
	local instance = self:superClass():create(unit)
	setmetatable(instance, self)
	self.__index = self
	instance.maximumFiringAltitude = 0
	instance.shellRange = 0
	instance.ammoCacheDirty = true
	instance.lastAmmoRefreshTime = nil
	return instance
end

function SkynetIADSSAMLauncher:invalidateAmmoCache()
	self.ammoCacheDirty = true
end

function SkynetIADSSAMLauncher:refreshAmmoIfNeeded(force)
	local now = (timer and timer.getTime and timer.getTime()) or 0
	if not self:isExist() then
		self.remainingNumberOfMissiles = 0
		self.remainingNumberOfShells = 0
		self.ammoCacheDirty = false
		self.lastAmmoRefreshTime = now
		return
	end
	local interval = SkynetIADSSAMLauncher.AMMO_RECONCILE_INTERVAL_SECONDS
	if force == true or self.ammoCacheDirty == true or self.lastAmmoRefreshTime == nil or (now - self.lastAmmoRefreshTime) >= interval then
		self:setupRangeData()
	end
end

function SkynetIADSSAMLauncher:setShellRange(range)
	if range and range > 0 then
		self.shellRange = range
	end
end

function SkynetIADSSAMLauncher:getShellRange()
	return self.shellRange
end

function SkynetIADSSAMLauncher:setupRangeData()
	self.remainingNumberOfMissiles = 0
	self.remainingNumberOfShells = 0
	if self:isExist() then
		local data = self:getDCSRepresentation():getAmmo()
		local initialNumberOfMissiles = 0
		local initialNumberOfShells = 0
		local maxRange = 0
		local maxAlt = 0
		--data becomes nil, when all missiles are fired
		if data then
			for i = 1, #data do
				local ammo = data[i]
				--we ignore checks on radar guidance types, since we are not interested in how exactly the missile is guided by the SAM site.
				if ammo.desc.category == Weapon.Category.MISSILE then
					--TODO: see what the difference is between Max and Min values, SA-3 has higher Min value than Max?, most likely it has to do with the box parameters supplied by launcher
					--to simplyfy we just use the larger value, sam sites need a few seconds of tracking time to fire, by that time contact has most likely closed in on the SAM site.
					local altMin = ammo.desc.rangeMaxAltMin or 0
					local altMax = ammo.desc.rangeMaxAltMax or 0
					maxRange = math.max(maxRange, altMin, altMax)
					maxAlt = math.max(maxAlt, ammo.desc.altMax or 0)
					self.remainingNumberOfMissiles = self.remainingNumberOfMissiles + ammo.count
					initialNumberOfMissiles = self.remainingNumberOfMissiles
				end
				if ammo.desc.category == Weapon.Category.SHELL then
					self.remainingNumberOfShells = self.remainingNumberOfShells + ammo.count
					initialNumberOfShells = self.remainingNumberOfShells
					if ammo.count > 0 and self.shellRange and self.shellRange > 0 then
						maxRange = math.max(maxRange, self.shellRange)
					end
				end
			end
			if self.fallbackRange and self.fallbackRange > 0 then
				maxRange = math.max(maxRange, self.fallbackRange)
			end
			if maxRange > 0 then
				self.maximumRange = maxRange
			end
			if maxAlt > 0 then
				self.maximumFiringAltitude = maxAlt
			end
			--if no distance was detected we run the code for the search radar. This happens when all in one units are passed like the shilka
			if self.maximumRange == 0 then
				--this is to prevent infinite calls between launcher and search radar
				if self.triedSensors <= 2 then
					SkynetIADSSAMSearchRadar.setupRangeData(self)
				end
			end
			-- conditions here are because setupRangeData() is called multiple times in the code to update ammo status, we set initial values only the first time the method is called
			if self.initialNumberOfMissiles == 0 then
				self.initialNumberOfMissiles = initialNumberOfMissiles
			end
			if self.initialNumberOfShells == 0 then
				self.initialNumberOfShells = initialNumberOfShells
			end
		elseif self.maximumRange == 0 and self.fallbackRange and self.fallbackRange > 0 then
			self.maximumRange = self.fallbackRange
		end
	end
	self.ammoCacheDirty = false
	self.lastAmmoRefreshTime = (timer and timer.getTime and timer.getTime()) or 0
end

function SkynetIADSSAMLauncher:getInitialNumberOfShells()
	return self.initialNumberOfShells
end

function SkynetIADSSAMLauncher:getRemainingNumberOfShells()
	self:refreshAmmoIfNeeded(false)
	return self.remainingNumberOfShells
end

function SkynetIADSSAMLauncher:getInitialNumberOfMissiles()
	return self.initialNumberOfMissiles
end

function SkynetIADSSAMLauncher:getRemainingNumberOfMissiles()
	self:refreshAmmoIfNeeded(false)
	return self.remainingNumberOfMissiles
end

function SkynetIADSSAMLauncher:getRange()
	return self.maximumRange
end

function SkynetIADSSAMLauncher:getMaximumFiringAltitude()
	return self.maximumFiringAltitude
end

function SkynetIADSSAMLauncher:isWithinFiringHeight(target)
	-- if no max firing height is set (radar quided AAA) then we use the vertical range, bit of a hack but probably ok for AAA
	if self:getMaximumFiringAltitude() > 0 then
		return self:getMaximumFiringAltitude() >= self:getHeight(target) 
	else
		return self:getRange() >= self:getHeight(target)
	end
end

function SkynetIADSSAMLauncher:isInRange(target)
	if self:isExist() == false then
		return false
	end
	return self:isWithinFiringHeight(target) and self:isInHorizontalRange(target)
end

end

--[[
SA-2 Launcher:
    {
        count=1,
        desc={
            Nmax=17,
            RCS=0.39669999480247,
            _origin="",
            altMax=25000,
            altMin=100,
            box={
                max={x=4.7303376197815, y=0.84564626216888, z=0.84564626216888},
                min={x=-5.8387970924377, y=-0.84564626216888, z=-0.84564626216888}
            },
            category=1,
            displayName="SA2V755",
            fuseDist=20,
            guidance=4,
            life=2,
            missileCategory=2,
            rangeMaxAltMax=30000,
            rangeMaxAltMin=40000,
            rangeMin=7000,
            typeName="SA2V755",
            warhead={caliber=500, explosiveMass=196, mass=196, type=1}
        }
    }
}
--]]

do

SkynetIADSHARMDetection = {}
SkynetIADSHARMDetection.__index = SkynetIADSHARMDetection

SkynetIADSHARMDetection.HARM_THRESHOLD_SPEED_KTS = 800

-- Verified passive anti-radiation weapon typeName patterns (defense-in-depth alongside Weapon.GuidanceType.RADAR_PASSIVE)
SkynetIADSHARMDetection.PASSIVE_ARM_PATTERNS = {
	"MAKO_A2G_C",
	"AGM_88",
	"AGM-88",
	"POBIT_F16V_AGM88",
	"POBIT_F16V_SIAW",
	"AARGM",
	"AGM_45",
	"AGM-45",
	"AGM_78",
	"AGM-78",
	"AGM_122",
	"AGM-122",
	"KH_58",
	"KH-58",
	"X_58",
	"X-58",
	"KH_31P",
	"KH-31P",
	"X_31P",
	"X-31P",
	"KH_25MPU",
	"KH-25MPU",
	"X_25MPU",
	"X-25MPU",
	"KH_28",
	"KH-28",
	"X_28",
	"X-28",
	"LD_10",
	"LD-10",
	"ALARM",
	"AS_37",
	"AS-37",
	"MARTEL",
}

function SkynetIADSHARMDetection:create(iads)
	local harmDetection = {}
	setmetatable(harmDetection, self)
	harmDetection.contacts = {}
	harmDetection.iads = iads
	harmDetection.contactRadarsEvaluated = {}
	return harmDetection
end

function SkynetIADSHARMDetection:setContacts(contacts)
	self.contacts = contacts
end

function SkynetIADSHARMDetection:isPassiveARM(contact)
	if not contact or not contact.isWeapon or not contact:isWeapon() then
		return false
	end
	if contact.isDecoy and contact:isDecoy() then
		return false
	end
	local desc = contact:getDesc() or {}
	-- Bombs (GBU-39, GBU-53/B, JDAM, LGB) are never passive ARMs
	if Weapon and Weapon.Category and desc.category == Weapon.Category.BOMB then
		return false
	end
	if Weapon and Weapon.GuidanceType and Weapon.GuidanceType.RADAR_PASSIVE ~= nil and desc.guidance == Weapon.GuidanceType.RADAR_PASSIVE then
		return true
	end
	local rawType = ""
	if contact.getRawTypeName then
		rawType = string.upper(contact:getRawTypeName())
	elseif desc.typeName then
		rawType = string.upper(desc.typeName)
	end
	if string.len(rawType) > 0 then
		for i = 1, #SkynetIADSHARMDetection.PASSIVE_ARM_PATTERNS do
			if string.find(rawType, SkynetIADSHARMDetection.PASSIVE_ARM_PATTERNS[i], 1, true) then
				return true
			end
		end
	end
	return false
end

function SkynetIADSHARMDetection:isStandoffMunition(contact)
	if not contact or not contact.isWeapon or not contact:isWeapon() then
		return false
	end
	if contact.isDecoy and contact:isDecoy() then
		return false
	end
	if self:isPassiveARM(contact) then
		return false
	end
	local desc = contact:getDesc() or {}
	local wCat = desc.category
	if Weapon and Weapon.Category then
		if wCat == Weapon.Category.BOMB or wCat == Weapon.Category.ROCKET then
			return true
		end
		if wCat == Weapon.Category.MISSILE then
			if Weapon.MissileCategory then
				if desc.missileCategory == Weapon.MissileCategory.AAM or desc.missileCategory == Weapon.MissileCategory.SAM then
					return false
				end
			end
			return true
		end
	end
	return false
end

function SkynetIADSHARMDetection:evaluateContacts()
	self:cleanAgedContacts()
	for i = 1, #self.contacts do
		local contact = self.contacts[i]
		local groundSpeed = contact:getGroundSpeedInKnots(0)
		-- If a contact has only been hit by a radar once its speed is 0: skip ONLY this contact, do not abort the loop
		if groundSpeed > 0 then
			local hasWeaponCheck = (contact.isWeapon ~= nil)
			local isWeaponContact = hasWeaponCheck and contact:isWeapon() or false
			local isConfirmedPassiveARM = isWeaponContact and self:isPassiveARM(contact) or false
			local isNonPassiveMunition = isWeaponContact and (not isConfirmedPassiveARM) and self:isStandoffMunition(contact) or false

			if hasWeaponCheck and not isWeaponContact then
				-- Aircraft / helicopter / unit: never trigger HARM shutdown (prevents F-22A / F-15EX supercruise false positives)
				if contact:isIdentifiedAsHARM() then
					contact:setHARMState(SkynetIADSContact.NOT_HARM)
				end
			elseif isNonPassiveMunition then
				-- Non-passive standoff PGMs (GBU-39, GBU-53/B, JSOW, JDAM, cruise missiles, rockets):
				-- do NOT force parent SAM EMCON shutdown, DO trigger range-gated Point-Defense wake-up
				if contact:isHARMStateUnknown() or contact:isIdentifiedAsHARM() then
					contact:setHARMState(SkynetIADSContact.NOT_HARM)
				end
				self:informRadarsOfIncomingMunition(contact)
			elseif isWeaponContact and not isConfirmedPassiveARM then
				-- Decoys (ADM-160B MALD, ADM-141A TALD), AAMs, SAMs, shells: never trigger HARM shutdown
				if contact:isHARMStateUnknown() or contact:isIdentifiedAsHARM() then
					contact:setHARMState(SkynetIADSContact.NOT_HARM)
				end
			else
				-- Confirmed passive ARM (weapon with RADAR_PASSIVE / verified ARM type) OR legacy unit-test mock without isWeapon
				local simpleAltitudeProfile = contact:getSimpleAltitudeProfile()
				local newRadarsToEvaluate = self:getNewRadarsThatHaveDetectedContact(contact)
				local matchesHARMCriteria = isConfirmedPassiveARM or (groundSpeed > SkynetIADSHARMDetection.HARM_THRESHOLD_SPEED_KTS and #simpleAltitudeProfile <= 2)
				if (#newRadarsToEvaluate > 0 and contact:isIdentifiedAsHARM() == false and matchesHARMCriteria) then
					local detectionProbability = self:getDetectionProbability(newRadarsToEvaluate)
					if (self:shallReactToHARM(detectionProbability)) then
						contact:setHARMState(SkynetIADSContact.HARM)
						if (self.iads:getDebugSettings().harmDefence) then
							self.iads:printOutputToLog("HARM IDENTIFIED: "..contact:getTypeName().." | DETECTION PROBABILITY WAS: "..detectionProbability.."%")
						end
					else
						contact:setHARMState(SkynetIADSContact.NOT_HARM)
						if (self.iads:getDebugSettings().harmDefence) then
							self.iads:printOutputToLog("HARM NOT IDENTIFIED: "..contact:getTypeName().." | DETECTION PROBABILITY WAS: "..detectionProbability.."%")
						end
					end
				end

				if (not isConfirmedPassiveARM and #simpleAltitudeProfile > 2 and contact:isIdentifiedAsHARM()) then
					contact:setHARMState(SkynetIADSContact.HARM_UNKNOWN)
					if (self.iads:getDebugSettings().harmDefence) then
						self.iads:printOutputToLog("CORRECTING HARM STATE: CONTACT IS NOT A HARM: "..contact:getName())
					end
				end

				if (contact:isIdentifiedAsHARM()) then
					self:informRadarsOfHARM(contact)
				end
			end
		end
	end
	self:cleanUpSiteTrackedMunitions()
end

function SkynetIADSHARMDetection:cleanUpSiteTrackedMunitions()
	local samSites = self.iads:getUsableSAMSites()
	for i = 1, #samSites do
		local site = samSites[i]
		if site.cleanUpOldObjectsIdentifiedAsHARMS then
			site:cleanUpOldObjectsIdentifiedAsHARMS()
		end
	end
	local ewRadars = self.iads:getUsableEarlyWarningRadars()
	for i = 1, #ewRadars do
		local site = ewRadars[i]
		if site.cleanUpOldObjectsIdentifiedAsHARMS then
			site:cleanUpOldObjectsIdentifiedAsHARMS()
		end
	end
end

function SkynetIADSHARMDetection:informRadarsOfIncomingMunition(contact)
	local samSites = self.iads:getUsableSAMSites()
	self:updateRadarsOfSitesIncomingMunition(samSites, contact)

	local ewRadars = self.iads:getUsableEarlyWarningRadars()
	self:updateRadarsOfSitesIncomingMunition(ewRadars, contact)
end

function SkynetIADSHARMDetection:updateRadarsOfSitesIncomingMunition(sites, contact)
	for i = 1, #sites do
		local site = sites[i]
		if site.informOfIncomingMunition then
			site:informOfIncomingMunition(contact)
		end
	end
end

function SkynetIADSHARMDetection:cleanAgedContacts()
	local activeContactRadars = {}
	for contact, radars in pairs (self.contactRadarsEvaluated) do
		if contact:getAge() < 32 then
			activeContactRadars[contact] = radars
		end
	end
	self.contactRadarsEvaluated = activeContactRadars
end

function SkynetIADSHARMDetection:getNewRadarsThatHaveDetectedContact(contact)
	local radarsFromContact = contact:getAbstractRadarElementsDetected()
	local evaluatedRadars = self.contactRadarsEvaluated[contact]
	local newRadars = {}
	if evaluatedRadars == nil then
		evaluatedRadars = {}
		self.contactRadarsEvaluated[contact] = evaluatedRadars
	end
	for i = 1, #radarsFromContact do
		local contactRadar = radarsFromContact[i]
		if self:isElementInTable(evaluatedRadars, contactRadar) == false then
			table.insert(evaluatedRadars, contactRadar)
			table.insert(newRadars, contactRadar)
		end
	end
	return newRadars
end

function SkynetIADSHARMDetection:isElementInTable(tbl, element)
	for i = 1, #tbl do
		local tblElement = tbl[i]
		if tblElement == element then
			return true
		end
	end
	return false
end

function SkynetIADSHARMDetection:informRadarsOfHARM(contact)
	local samSites = self.iads:getUsableSAMSites()
	self:updateRadarsOfSites(samSites, contact)
	
	local ewRadars = self.iads:getUsableEarlyWarningRadars()
	self:updateRadarsOfSites(ewRadars, contact)
end

function SkynetIADSHARMDetection:updateRadarsOfSites(sites, contact)
	for i = 1, #sites do
		local site = sites[i]
		site:informOfHARM(contact)
	end
end

function SkynetIADSHARMDetection:shallReactToHARM(chance)
	return chance >=  math.random(1, 100)
end

function SkynetIADSHARMDetection:getDetectionProbability(radars)
	local detectionChance = 0
	local missChance = 100
	local detection = 0
	for i = 1, #radars do
		detection = radars[i]:getHARMDetectionChance()
		if ( detectionChance == 0 ) then
			detectionChance = detection
		else
			detectionChance = detectionChance + (detection * (missChance / 100))
		end	
		missChance = 100 - detection
	end
	return detectionChance
end

end



