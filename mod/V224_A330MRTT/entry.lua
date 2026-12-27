-- V224 A330 MRTT 1.0.0: AI tanker, two aircraft: V224_A330MRTT (two wing pod hoses), V224_A330MRTT_BOOM (centerline boom). VMFA-224 Skunkworks, coffeeware: see LICENSE.txt
-- The server and all clients must run the same version. Source: https://github.com/vmfa224-skunkworks/A330-MRTT
-- THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA.
declare_plugin("V224 A330 MRTT", {
	installed = true, dirName = current_mod_path, displayName = _("V224 A330 MRTT"),
	version = "1.0.0", state = "installed", developerName = "VMFA-224",
	info = _("AI tanker: Airbus A330 MRTT in two types, with two hose-and-drogue wing pods or with a centerline boom. THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA."),
})
mount_vfs_model_path(current_mod_path .. "/Shapes")
mount_vfs_texture_path(current_mod_path .. "/Textures")
mount_vfs_liveries_path(current_mod_path .. "/Liveries")

-- Tail logo lights: two lamps on the horizontal stabilizer shine on the fin at night. The same lamps are in light groups 2 and 5 to 12, appended to the lights of each aircraft
local TAIL_LIGHTS = {
	V224_A330MRTT = {
		[2] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[5] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[6] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[7] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[8] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[9] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[10] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[11] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[12] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
	},
	V224_A330MRTT_BOOM = {
		[2] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[5] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[6] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[7] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[8] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[9] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[10] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[11] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
		[12] = {
			{ typename = "Spot", position = {-26.50, 2.63, -6.00}, direction = {azimuth = math.rad(70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
			{ typename = "Spot", position = {-26.50, 2.63, 6.00}, direction = {azimuth = math.rad(-70.1), elevation = math.rad(-27.9)}, color = {1, 0.72, 0.35, 0.065}, range = 250, angle_max = math.rad(80), angle_min = math.rad(50) },
		},
	},
}
local add_aircraft_plain = add_aircraft
local function add_aircraft(t)
	local groups = t.lights_data.lights
	for g, lamps in pairs(TAIL_LIGHTS[t.Name]) do
		groups[g] = groups[g] or { typename = "collection", lights = {} }
		for _, l in ipairs(lamps) do table.insert(groups[g].lights, l) end
	end
	add_aircraft_plain(t)
end

local BASKET_1   = {-31.900, -4.758, -19.600}
local BASKET_2   = {-31.900, -4.758,  19.600}

local NOSE_DEPTH         = 5.04
local MAIN_DEPTH         = 5.21
local NOSE_GEAR_X        = 21.33
local MAIN_GEAR_X        = -0.85
local MAIN_GEAR_Z        = 5.342
local NOSE_STROKE        = {0.45, 0.28}
local MAIN_STROKE        = {0.60, 0.40}
local NOSE_WHEEL_D       = 1.05
local MAIN_WHEEL_D       = 1.40

local NOZZLE_L           = {2.60, -2.55, -9.37}
local NOZZLE_R           = {2.60, -2.55,  9.37}
local NOZZLE_D           = 1.89
local ENGINE_FIRE_X      = 6.26

local WING_TIP           = {-10.60, 4.09, 30.15}
local WING_ROOT_FIRE     = {3.37, -1.05, 4.50}
local WING_MID_FIRE      = {0.70, -0.14, 10.50}
local BELLY_FIRE         = {3.00, -1.80, 0.00}

local CREW_PILOT         = {25.20, 0.85, -0.53}
local CREW_COPILOT       = {25.20, 0.85,  0.53}
local CREW_OPERATOR      = {23.20, 0.85,  0.00}

local LENGTH, SPAN, HEIGHT = 58.82, 60.30, 16.83

local REFUELING_POINTS_COUNT = 2
local TANKER_TYPE            = 0

local M_EMPTY    = 125000.0
local M_MAX      = 233000.0
local M_FUEL     = 108000.0
local M_NOMINAL  = 180000.0
local WING_AREA  = 361.6
local H_MAX      = 12634.0
local MACH_MAX   = 0.86
local V_MAX      = 253.8
local V_CRUISE   = 241.7
local THRUST_N   = 632540.0
local G          = 9.80665

local function thrust_row(mach, newton) return {mach, newton, newton} end

local function nozzle(pos, number)
	return { pos = pos, elevation = 0, diameter = NOZZLE_D, exhaust_length_ab = 9.4, exhaust_length_ab_K = 0.7,
		smokiness_level = 0.01, engine_number = number }
end
local function mirror(p) return {p[1], p[2], -p[3]} end
local function crew(pos) return { ejection_seat_name = 0, drop_canopy_name = 0, pos = pos } end

local STROBES, SPOTS, NAVLIGHTS = 1, 2, 3

add_aircraft({
	Name        = 'V224_A330MRTT',
	DisplayName = _('A330 MRTT'),
	Picture     = "KC135.png",
	Rate        = "100",
	Shape       = "v224_a330mrtt",
	WorldID     = WSTYPE_PLACEHOLDER,

	shape_table_data = {
		{
			file        = 'v224_a330mrtt',
			life        = 18,
			vis         = 3,
			desrt       = 'kc-135-oblomok',
			fire        = {300, 2},
			username    = 'V224_A330MRTT',
			index       = WSTYPE_PLACEHOLDER,
			classname   = "lLandPlane",
			positioning = "BYNORMAL",
		},
		{ name = "kc-135-oblomok", file = "kc-135-oblomok", fire = {240, 2} },
	},

	net_animation = { 72, 950, 951, 952, 953, 954, 955 },

	CanopyGeometry = makeAirplaneCanopyGeometry(LOOK_AVERAGE, LOOK_AVERAGE, LOOK_AVERAGE),
	mapclasskey    = "P0091000064",
	attribute      = { wsType_Air, wsType_Airplane, wsType_Cruiser, WSTYPE_PLACEHOLDER,
		"Tankers", "Refuelable", "Datalink", "Link16" },
	Categories     = { "{8A302789-A55D-4897-B647-66493FA6826F}", "Tanker" },
	EPLRS          = true,
	TACAN          = true,

	singleInFlight         = true,
	is_tanker              = true,
	tanker_type            = TANKER_TYPE,
	refueling_points_count = REFUELING_POINTS_COUNT,
	refueling_points = {
		[1] = { pos = BASKET_1, clientType = 3 },
		[2] = { pos = BASKET_2, clientType = 3 },
	},

	length = LENGTH, height = HEIGHT, wing_span = SPAN, WingSpan = SPAN, wing_area = WING_AREA,
	wing_tip_pos = WING_TIP,
	RCS = 84, IR_emission_coeff = 3.5, IR_emission_coeff_ab = 0,
	brakeshute_name = 0, has_speedbrake = false, stores_number = 0, has_differential_stabilizer = false,

	M_empty = M_EMPTY, M_nominal = M_NOMINAL, M_max = M_MAX, M_fuel_max = M_FUEL, H_max = H_MAX,
	EmptyWeight = M_EMPTY, MaxFuelWeight = M_FUEL, MaxTakeOffWeight = M_MAX, MaxHeight = H_MAX, MaxSpeed = V_MAX * 3.6,
	average_fuel_consumption = 0.565,
	range = 16100,

	CAS_min = 49, V_opt = V_CRUISE, V_take_off = 64, V_land = 54,
	V_max_sea_level = V_MAX, V_max_h = V_MAX, Mach_max = MACH_MAX, Vy_max = 9.5,
	Ny_min = 0.5, Ny_max = 2.5, Ny_max_e = 2, AOA_take_off = 0.15, bank_angle_max = 30, flaps_maneuver = 0.57,

	tand_gear_max = 0.577,
	nose_gear_pos = { NOSE_GEAR_X, -(NOSE_DEPTH + NOSE_STROKE[2]), 0 },
	main_gear_pos = { MAIN_GEAR_X, -(MAIN_DEPTH + MAIN_STROKE[2]), MAIN_GEAR_Z },
	nose_gear_wheel_diameter = NOSE_WHEEL_D, main_gear_wheel_diameter = MAIN_WHEEL_D,
	nose_gear_amortizer_direct_stroke = 0, main_gear_amortizer_direct_stroke = 0,
	nose_gear_amortizer_reversal_stroke = -NOSE_STROKE[1], main_gear_amortizer_reversal_stroke = -MAIN_STROKE[1],
	nose_gear_amortizer_normal_weight_stroke = -NOSE_STROKE[2], main_gear_amortizer_normal_weight_stroke = -MAIN_STROKE[2],

	has_afteburner = false, engines_count = 2,
	thrust_sum_max = THRUST_N / G, thrust_sum_ab = THRUST_N / G,
	engines_nozzles = { [1] = nozzle(NOZZLE_L, 1), [2] = nozzle(NOZZLE_R, 2) },

	crew_members = { [1] = crew(CREW_PILOT), [2] = crew(CREW_COPILOT), [3] = crew(CREW_OPERATOR) },
	mechanimations = "Default",

	radar_can_see_ground = true, detection_range_max = 0,
	Sensors = { RWR = "Abstract RWR" },
	passivCounterm = {
		CMDS_Edit = true, SingleChargeTotal = 210,
		chaff = {default = 90, increment = 30, chargeSz = 1},
		flare = {default = 120, increment = 30, chargeSz = 1},
	},
	Countermeasures = { IRCM = "AN/ALQ-157", DISPENSER = "AN/ALE-47" },
	Pylons = {},
	Tasks = { aircraft_task(Refueling) },
	DefaultTask = aircraft_task(Refueling),

	fires_pos = {
		[1] = BELLY_FIRE,
		[2] = WING_ROOT_FIRE, [3] = mirror(WING_ROOT_FIRE), [4] = WING_ROOT_FIRE, [5] = mirror(WING_ROOT_FIRE),
		[6] = WING_MID_FIRE, [7] = mirror(WING_MID_FIRE),
		[8]  = {ENGINE_FIRE_X, NOZZLE_R[2], NOZZLE_R[3]}, [9]  = {ENGINE_FIRE_X, NOZZLE_L[2], NOZZLE_L[3]},
		[10] = {ENGINE_FIRE_X, NOZZLE_R[2], NOZZLE_R[3]}, [11] = {ENGINE_FIRE_X, NOZZLE_L[2], NOZZLE_L[3]},
	},
	Damage = verbose_to_dmg_properties({
		["COCKPIT"]          = {critical_damage = 20, droppable = false},
		["FUSELAGE_TOP"]     = {critical_damage = 7,  droppable = false},
		["FUSELAGE_BOTTOM"]  = {critical_damage = 7,  droppable = false},
		["TAIL_BOTTOM"]      = {critical_damage = 5,  droppable = false},
		["WING_L_IN"]        = {critical_damage = 20, droppable = false},
		["WING_R_IN"]        = {critical_damage = 20, droppable = false},
		["WING_L_OUT"]       = {critical_damage = 8,  droppable = false},
		["WING_R_OUT"]       = {critical_damage = 8,  droppable = false},
		["ENGINE_L_VNUTR"]   = {critical_damage = 3,  droppable = false},
		["ENGINE_R_VNUTR"]   = {critical_damage = 3,  droppable = false},
		["FIN_L_BOTTOM"]     = {critical_damage = 9,  droppable = false},
		["STABILIZER_L_IN"]  = {critical_damage = 5,  droppable = false},
		["STABILIZER_R_IN"]  = {critical_damage = 5,  droppable = false},
		["FRONT_GEAR_BOX"]   = {critical_damage = 5,  droppable = false},
		["LEFT_GEAR_BOX"]    = {critical_damage = 5,  droppable = false},
		["RIGHT_GEAR_BOX"]   = {critical_damage = 5,  droppable = false},
	}, {}),
	DamageParts = { [1] = "kc-135-oblomok-wing-r", [2] = "kc-135-oblomok-wing-l" },

	SFM_Data = {
		aerodynamics = {
			Cy0 = 0.189, Mzalfa = 4.355, Mzalfadt = 0.8, kjx = 2.75, kjz = 0.00125, Czbe = -0.0086,
			cx_gear = 0.0199, cx_flap = 0.042, cy_flap = 1.06, cx_brk = 0.049,
			table_data = {
				{0, 0.015, 0.0839, 0.0394, 0, 0.23, 23.4, 1.98},
				{0.2, 0.0146, 0.085, 0.0392, 0, 0.58, 23.1, 1.98},
				{0.25, 0.0143, 0.0856, 0.0391, 0, 0.72, 23, 1.98},
				{0.3, 0.0141, 0.0864, 0.039, 0, 0.86, 22.8, 1.98},
				{0.35, 0.0139, 0.0874, 0.0389, 0, 0.99, 20.8, 1.83},
				{0.4, 0.0138, 0.0885, 0.0389, 0, 1.12, 18.8, 1.68},
				{0.45, 0.0137, 0.0899, 0.0388, 0, 1.25, 18.6, 1.68},
				{0.5, 0.0136, 0.0915, 0.0388, 0, 1.37, 17.1, 1.57},
				{0.55, 0.0136, 0.0934, 0.0388, 0, 1.5, 14, 1.31},
				{0.6, 0.0136, 0.0957, 0.0388, 0, 1.62, 10.8, 1.03},
				{0.65, 0.0136, 0.0983, 0.0388, 0, 1.62, 9.2, 0.9},
				{0.7, 0.0136, 0.1015, 0.0386, 0.0006, 1.62, 8.9, 0.89},
				{0.75, 0.0136, 0.1053, 0.0394, 0.001, 1.62, 8.4, 0.87},
				{0.8, 0.0138, 0.1099, 0.0412, 0.001, 1.62, 7.7, 0.81},
				{0.84, 0.0145, 0.1144, 0.0366, 0.0396, 1.62, 6.7, 0.72},
				{0.88, 0.0149, 0.1144, 0.0503, 0.1498, 1.62, 5.5, 0.59},
				{0.92, 0.02, 0.1144, 0.1427, 0, 1.62, 4.7, 0.5},
				{1, 0.0502, 0.1144, 0.0387, 0, 1.62, 4.7, 0.5},
				{1.2, 0.0499, 0.1144, 0.0386, 0, 1.62, 4.7, 0.5},
			},
		},
		engine = {
			Nmg = 60, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1, type = "TurboJet",
			hMaxEng = 13.9, dcx_eng = 0.0064, cemax = 0.97, cefor = 0.97,
			dpdh_m = 12320, dpdh_f = 12320,
			table_data = {
				thrust_row(0, 632540),
				thrust_row(0.2, 513200),
				thrust_row(0.25, 490400),
				thrust_row(0.3, 467900),
				thrust_row(0.35, 419700),
				thrust_row(0.4, 364900),
				thrust_row(0.45, 319400),
				thrust_row(0.5, 291300),
				thrust_row(0.55, 279300),
				thrust_row(0.6, 274300),
				thrust_row(0.65, 270800),
				thrust_row(0.7, 269500),
				thrust_row(0.75, 268400),
				thrust_row(0.8, 267500),
				thrust_row(0.86, 266500),
				thrust_row(1, 254000),
				thrust_row(1.2, 228600),
			},
		},
	},

	lights_data = {
		typename = "collection",
		lights = {
			[STROBES] = { typename = "collection", lights = {
				{ typename = "natostrobelight", connector = "BANO_5", argument_1 = 195, period = 1.2, color = {1, 0.1, 0.05} },
				{ typename = "natostrobelight", connector = "BANO_4", argument_1 = 194, period = 1.2, phase_shift = 0.5, color = {1, 0.1, 0.05} },
			} },
			[SPOTS] = { typename = "collection", lights = {
				{ typename = "spotlight", connector = "MAIN_SPOT_PTR",   argument = 209 },
				{ typename = "spotlight", connector = "RESERV_SPOT_PTR", argument = 208 },
			} },
			[NAVLIGHTS] = { typename = "collection", lights = {
				{ typename = "omnilight", connector = "BANO_1", color = {0.99, 0.11, 0.3},  argument = 190 },
				{ typename = "omnilight", connector = "BANO_2", color = {0, 0.894, 0.6},    argument = 191 },
			} },
		},
	},
})

do
local BOOM_POINT = {-29.610, -7.580, 0.000}
local RECEPTACLE = {21.000, 2.700, 0.000}

local NOSE_DEPTH         = 5.04
local MAIN_DEPTH         = 5.21
local NOSE_GEAR_X        = 21.33
local MAIN_GEAR_X        = -0.85
local MAIN_GEAR_Z        = 5.342
local NOSE_STROKE        = {0.45, 0.28}
local MAIN_STROKE        = {0.60, 0.40}
local NOSE_WHEEL_D       = 1.05
local MAIN_WHEEL_D       = 1.40

local NOZZLE_L           = {2.60, -2.55, -9.37}
local NOZZLE_R           = {2.60, -2.55,  9.37}
local NOZZLE_D           = 1.89
local ENGINE_FIRE_X      = 6.26

local WING_TIP           = {-10.60, 4.09, 30.15}
local WING_ROOT_FIRE     = {3.37, -1.05, 4.50}
local WING_MID_FIRE      = {0.70, -0.14, 10.50}
local BELLY_FIRE         = {3.00, -1.80, 0.00}

local CREW_PILOT         = {25.20, 0.85, -0.53}
local CREW_COPILOT       = {25.20, 0.85,  0.53}
local CREW_OPERATOR      = {23.20, 0.85,  0.00}

local LENGTH, SPAN, HEIGHT = 58.82, 60.30, 16.83

local REFUELING_POINTS_COUNT = 1
local TANKER_TYPE            = 1

local M_EMPTY    = 125000.0
local M_MAX      = 233000.0
local M_FUEL     = 108000.0
local M_NOMINAL  = 180000.0
local WING_AREA  = 361.6
local H_MAX      = 12634.0
local MACH_MAX   = 0.86
local V_MAX      = 253.8
local V_CRUISE   = 241.7
local THRUST_N   = 632540.0
local G          = 9.80665

local function thrust_row(mach, newton) return {mach, newton, newton} end

local function nozzle(pos, number)
	return { pos = pos, elevation = 0, diameter = NOZZLE_D, exhaust_length_ab = 9.4, exhaust_length_ab_K = 0.7,
		smokiness_level = 0.01, engine_number = number }
end
local function mirror(p) return {p[1], p[2], -p[3]} end
local function crew(pos) return { ejection_seat_name = 0, drop_canopy_name = 0, pos = pos } end

local STROBES, SPOTS, NAVLIGHTS = 1, 2, 3

add_aircraft({
	Name        = 'V224_A330MRTT_BOOM',
	DisplayName = _('A330 MRTT (boom)'),
	Picture     = "KC135.png",
	Rate        = "100",
	Shape       = "v224_a330mrtt_boom",
	WorldID     = WSTYPE_PLACEHOLDER,

	shape_table_data = {
		{
			file        = 'v224_a330mrtt_boom',
			life        = 18,
			vis         = 3,
			desrt       = 'kc-135-oblomok',
			fire        = {300, 2},
			username    = 'V224_A330MRTT_BOOM',
			index       = WSTYPE_PLACEHOLDER,
			classname   = "lLandPlane",
			positioning = "BYNORMAL",
		},
		{ name = "kc-135-oblomok", file = "kc-135-oblomok", fire = {240, 2} },
	},

	CanopyGeometry = makeAirplaneCanopyGeometry(LOOK_AVERAGE, LOOK_AVERAGE, LOOK_AVERAGE),
	mapclasskey    = "P0091000064",
	attribute      = { wsType_Air, wsType_Airplane, wsType_Cruiser, WSTYPE_PLACEHOLDER,
		"Tankers", "Refuelable", "Datalink", "Link16" },
	Categories     = { "{8A302789-A55D-4897-B647-66493FA6826F}", "Tanker" },
	EPLRS          = true,
	TACAN          = true,

	singleInFlight         = true,
	is_tanker              = 1,
	tanker_type            = TANKER_TYPE,
	refueling_points_count = REFUELING_POINTS_COUNT,
	air_refuel_receptacle_pos = RECEPTACLE,
	refueling_points = {
		[1] = { pos = BOOM_POINT, clientType = 3 },
	},

	length = LENGTH, height = HEIGHT, wing_span = SPAN, WingSpan = SPAN, wing_area = WING_AREA,
	wing_tip_pos = WING_TIP,
	RCS = 84, IR_emission_coeff = 3.5, IR_emission_coeff_ab = 0,
	brakeshute_name = 0, has_speedbrake = false, stores_number = 0, has_differential_stabilizer = false,

	M_empty = M_EMPTY, M_nominal = M_NOMINAL, M_max = M_MAX, M_fuel_max = M_FUEL, H_max = H_MAX,
	EmptyWeight = M_EMPTY, MaxFuelWeight = M_FUEL, MaxTakeOffWeight = M_MAX, MaxHeight = H_MAX, MaxSpeed = V_MAX * 3.6,
	average_fuel_consumption = 0.565,
	range = 16100,

	CAS_min = 49, V_opt = V_CRUISE, V_take_off = 64, V_land = 54,
	V_max_sea_level = V_MAX, V_max_h = V_MAX, Mach_max = MACH_MAX, Vy_max = 9.5,
	Ny_min = 0.5, Ny_max = 2.5, Ny_max_e = 2, AOA_take_off = 0.15, bank_angle_max = 30, flaps_maneuver = 0.57,

	tand_gear_max = 0.577,
	nose_gear_pos = { NOSE_GEAR_X, -(NOSE_DEPTH + NOSE_STROKE[2]), 0 },
	main_gear_pos = { MAIN_GEAR_X, -(MAIN_DEPTH + MAIN_STROKE[2]), MAIN_GEAR_Z },
	nose_gear_wheel_diameter = NOSE_WHEEL_D, main_gear_wheel_diameter = MAIN_WHEEL_D,
	nose_gear_amortizer_direct_stroke = 0, main_gear_amortizer_direct_stroke = 0,
	nose_gear_amortizer_reversal_stroke = -NOSE_STROKE[1], main_gear_amortizer_reversal_stroke = -MAIN_STROKE[1],
	nose_gear_amortizer_normal_weight_stroke = -NOSE_STROKE[2], main_gear_amortizer_normal_weight_stroke = -MAIN_STROKE[2],

	has_afteburner = false, engines_count = 2,
	thrust_sum_max = THRUST_N / G, thrust_sum_ab = THRUST_N / G,
	engines_nozzles = { [1] = nozzle(NOZZLE_L, 1), [2] = nozzle(NOZZLE_R, 2) },

	crew_members = { [1] = crew(CREW_PILOT), [2] = crew(CREW_COPILOT), [3] = crew(CREW_OPERATOR) },
	mechanimations = "Default",

	radar_can_see_ground = true, detection_range_max = 0,
	Sensors = { RWR = "Abstract RWR" },
	passivCounterm = {
		CMDS_Edit = true, SingleChargeTotal = 210,
		chaff = {default = 90, increment = 30, chargeSz = 1},
		flare = {default = 120, increment = 30, chargeSz = 1},
	},
	Countermeasures = { IRCM = "AN/ALQ-157", DISPENSER = "AN/ALE-47" },
	Pylons = {},
	Tasks = { aircraft_task(Refueling) },
	DefaultTask = aircraft_task(Refueling),

	fires_pos = {
		[1] = BELLY_FIRE,
		[2] = WING_ROOT_FIRE, [3] = mirror(WING_ROOT_FIRE), [4] = WING_ROOT_FIRE, [5] = mirror(WING_ROOT_FIRE),
		[6] = WING_MID_FIRE, [7] = mirror(WING_MID_FIRE),
		[8]  = {ENGINE_FIRE_X, NOZZLE_R[2], NOZZLE_R[3]}, [9]  = {ENGINE_FIRE_X, NOZZLE_L[2], NOZZLE_L[3]},
		[10] = {ENGINE_FIRE_X, NOZZLE_R[2], NOZZLE_R[3]}, [11] = {ENGINE_FIRE_X, NOZZLE_L[2], NOZZLE_L[3]},
	},
	Damage = verbose_to_dmg_properties({
		["COCKPIT"]          = {critical_damage = 20, droppable = false},
		["FUSELAGE_TOP"]     = {critical_damage = 7,  droppable = false},
		["FUSELAGE_BOTTOM"]  = {critical_damage = 7,  droppable = false},
		["TAIL_BOTTOM"]      = {critical_damage = 5,  droppable = false},
		["WING_L_IN"]        = {critical_damage = 20, droppable = false},
		["WING_R_IN"]        = {critical_damage = 20, droppable = false},
		["WING_L_OUT"]       = {critical_damage = 8,  droppable = false},
		["WING_R_OUT"]       = {critical_damage = 8,  droppable = false},
		["ENGINE_L_VNUTR"]   = {critical_damage = 3,  droppable = false},
		["ENGINE_R_VNUTR"]   = {critical_damage = 3,  droppable = false},
		["FIN_L_BOTTOM"]     = {critical_damage = 9,  droppable = false},
		["STABILIZER_L_IN"]  = {critical_damage = 5,  droppable = false},
		["STABILIZER_R_IN"]  = {critical_damage = 5,  droppable = false},
		["FRONT_GEAR_BOX"]   = {critical_damage = 5,  droppable = false},
		["LEFT_GEAR_BOX"]    = {critical_damage = 5,  droppable = false},
		["RIGHT_GEAR_BOX"]   = {critical_damage = 5,  droppable = false},
	}, {}),
	DamageParts = { [1] = "kc-135-oblomok-wing-r", [2] = "kc-135-oblomok-wing-l" },

	SFM_Data = {
		aerodynamics = {
			Cy0 = 0.189, Mzalfa = 4.355, Mzalfadt = 0.8, kjx = 2.75, kjz = 0.00125, Czbe = -0.0086,
			cx_gear = 0.0199, cx_flap = 0.042, cy_flap = 1.06, cx_brk = 0.049,
			table_data = {
				{0, 0.015, 0.0839, 0.0394, 0, 0.23, 23.4, 1.98},
				{0.2, 0.0146, 0.085, 0.0392, 0, 0.58, 23.1, 1.98},
				{0.25, 0.0143, 0.0856, 0.0391, 0, 0.72, 23, 1.98},
				{0.3, 0.0141, 0.0864, 0.039, 0, 0.86, 22.8, 1.98},
				{0.35, 0.0139, 0.0874, 0.0389, 0, 0.99, 20.8, 1.83},
				{0.4, 0.0138, 0.0885, 0.0389, 0, 1.12, 18.8, 1.68},
				{0.45, 0.0137, 0.0899, 0.0388, 0, 1.25, 18.6, 1.68},
				{0.5, 0.0136, 0.0915, 0.0388, 0, 1.37, 17.1, 1.57},
				{0.55, 0.0136, 0.0934, 0.0388, 0, 1.5, 14, 1.31},
				{0.6, 0.0136, 0.0957, 0.0388, 0, 1.62, 10.8, 1.03},
				{0.65, 0.0136, 0.0983, 0.0388, 0, 1.62, 9.2, 0.9},
				{0.7, 0.0136, 0.1015, 0.0386, 0.0006, 1.62, 8.9, 0.89},
				{0.75, 0.0136, 0.1053, 0.0394, 0.001, 1.62, 8.4, 0.87},
				{0.8, 0.0138, 0.1099, 0.0412, 0.001, 1.62, 7.7, 0.81},
				{0.84, 0.0145, 0.1144, 0.0366, 0.0396, 1.62, 6.7, 0.72},
				{0.88, 0.0149, 0.1144, 0.0503, 0.1498, 1.62, 5.5, 0.59},
				{0.92, 0.02, 0.1144, 0.1427, 0, 1.62, 4.7, 0.5},
				{1, 0.0502, 0.1144, 0.0387, 0, 1.62, 4.7, 0.5},
				{1.2, 0.0499, 0.1144, 0.0386, 0, 1.62, 4.7, 0.5},
			},
		},
		engine = {
			Nmg = 60, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1, type = "TurboJet",
			hMaxEng = 13.9, dcx_eng = 0.0064, cemax = 0.97, cefor = 0.97,
			dpdh_m = 12320, dpdh_f = 12320,
			table_data = {
				thrust_row(0, 632540),
				thrust_row(0.2, 513200),
				thrust_row(0.25, 490400),
				thrust_row(0.3, 467900),
				thrust_row(0.35, 419700),
				thrust_row(0.4, 364900),
				thrust_row(0.45, 319400),
				thrust_row(0.5, 291300),
				thrust_row(0.55, 279300),
				thrust_row(0.6, 274300),
				thrust_row(0.65, 270800),
				thrust_row(0.7, 269500),
				thrust_row(0.75, 268400),
				thrust_row(0.8, 267500),
				thrust_row(0.86, 266500),
				thrust_row(1, 254000),
				thrust_row(1.2, 228600),
			},
		},
	},

	lights_data = {
		typename = "collection",
		lights = {
			[STROBES] = { typename = "collection", lights = {
				{ typename = "natostrobelight", connector = "BANO_5", argument_1 = 195, period = 1.2, color = {1, 0.1, 0.05} },
				{ typename = "natostrobelight", connector = "BANO_4", argument_1 = 194, period = 1.2, phase_shift = 0.5, color = {1, 0.1, 0.05} },
			} },
			[SPOTS] = { typename = "collection", lights = {
				{ typename = "spotlight", connector = "MAIN_SPOT_PTR",   argument = 209 },
				{ typename = "spotlight", connector = "RESERV_SPOT_PTR", argument = 208 },
			} },
			[NAVLIGHTS] = { typename = "collection", lights = {
				{ typename = "omnilight", connector = "BANO_1", color = {0.99, 0.11, 0.3},  argument = 190 },
				{ typename = "omnilight", connector = "BANO_2", color = {0, 0.894, 0.6},    argument = 191 },
			} },
		},
	},
})
end

plugin_done()
