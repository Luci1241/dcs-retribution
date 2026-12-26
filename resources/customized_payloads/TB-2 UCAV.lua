local unitPayloads = {
	["name"] = "TB-2 UCAV",
	["payloads"] = {
		[1] = {
			["name"] = "CAS",
			["pylons"] = {
				[1] = {
					["CLSID"] = "{MAMC}",
					["num"] = 1,
				},
				[2] = {
					["CLSID"] = "{MAML}",
					["num"] = 2,
				},
				[3] = {
					["CLSID"] = "{MAML}",
					["num"] = 3,
				},
				[4] = {
					["CLSID"] = "{MAMC}",
					["num"] = 4,
				},
			},
			["tasks"] = {
				[1] = 31,
			},
		},
		[2] = {
			["name"] = "STRIKE",
			["pylons"] = {
				[1] = {
					["CLSID"] = "{MAMC}",
					["num"] = 1,
				},
				[2] = {
					["CLSID"] = "{MAML}",
					["num"] = 2,
				},
				[3] = {
					["CLSID"] = "{MAML}",
					["num"] = 3,
				},
				[4] = {
					["CLSID"] = "{MAMC}",
					["num"] = 4,
				},
			},
			["tasks"] = {
				[1] = 32,
			},
		},
	},
	["tasks"] = {
	},
	["unitType"] = "TB-2 UCAV",
}
return unitPayloads
