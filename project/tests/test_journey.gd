extends RefCounted
## The six places between the lifeboat and the Monolith, in the level itself: what each lets him do, what a wrong choice
## looks like, that every wrong choice can be taken back, and that nobody is stranded or sent back too far. The rules by
## themselves are in tests/unit/test_journey.cpp. Everything here goes through real key events, unless it says not.

const RoutePlayer := preload("res://tests/route_player.gd")
const GAME := "res://scenes/level/game.tscn"
const SAVE_FILE := "save.dat"
const SHORE := 0
const ABYSS := 1
const MONOLITH := 2
const AWAKENED := 3
const HALL := 1
const GALLERY := 2
const MURAL := 3
const ABYSS_SAVE := "dagon_save=1\nbeat=abyss\ncheckpoint=PastTheTrench\n"
const MONOLITH_SAVE := "dagon_save=1\nbeat=monolith\ncheckpoint=Monolith\n"


func _start(h, beat: int, waypoint := 0) -> RefCounted:
	var session: Node = (load(GAME) as PackedScene).instantiate()
	session.set_start(beat, true, false)
	session.set_start_waypoint(waypoint)
	await h.load_with(session, true)
	var route = RoutePlayer.new(h)
	await h.landed_on_floor(route.player())
	await h.wait_for_control(route.player())
	return route


func _line(id: String) -> String:
	for line in FileAccess.get_file_as_string("res://narration/script.txt").split("\n"):
		if line.begins_with(id + "|"):
			return line.split("|", true, 2)[2]
	return "no line %s" % id


func _says(h, route, id: String, what: String) -> void:
	h.check(route.caption().visible and route.caption().text == _line(id), "%s: the caption reads '%s'" % [what, route.caption().text])


func _face(h, route, facing: int) -> void:
	route.player().face(facing)
	await h.steps(2)


## Holds a way and hops whenever he is stopped, for a time, and returns the farthest he got.
func _push_on(h, route, key: Key, frames: int) -> float:
	var body: CharacterBody2D = route.player()
	var farthest := body.global_position.x
	h.send(h.key_event(key, true))
	for i in frames / 20:
		h.send(h.key_event(KEY_SPACE, true))
		await h.steps(16)
		h.send(h.key_event(KEY_SPACE, false))
		await h.steps(4)
		farthest = maxf(farthest, body.global_position.x) if key == KEY_D else minf(farthest, body.global_position.x)
	h.send(h.key_event(key, false))
	await h.steps(20)
	return farthest


## ---- The Shore: the line and the spar ----


func test_the_gully_cannot_be_jumped_and_a_fall_into_it_is_climbed_out_of(h) -> void:
	var route = await _start(h, SHORE)
	await h.stand_at(route.player(), Vector2(340, -8))
	h.check(await _push_on(h, route, KEY_D, 400) < 482.0, "he got over the gully with no spar, to %s" % route.player().global_position)
	await h.stand_at(route.player(), Vector2(450, 32))
	h.check(await route.go_to(380.0, 400), "he cannot climb back out of the gully")


## Every way the line can run, pulled, and hauled back. Only one lays the spar across, and the others say what they did.
func test_only_one_way_of_running_the_line_lays_the_spar_across_and_the_others_are_taken_back(h) -> void:
	for wrong in [[false, false, 1, "shore.spar_back"], [true, false, 1, "shore.spar_back"], [false, true, 2, "shore.spar_hoisted"]]:
		var route = await _start(h, SHORE)
		var salvage: Node = route.stage("Salvage")
		if wrong[0]:
			await route.go_to(322.0)
			await route.use("Lead the line under the anchor")
		if wrong[1]:
			await route.go_to(384.0)
			await route.use("Make the line fast at the foot")
		await route.go_to(186.0)
		await route.use("Knock out the peg")
		await route.still(salvage)
		await h.steps(2)
		h.check(salvage.get_spar() == wrong[2] and not salvage.is_across(), "%s left the spar at %d" % [wrong, salvage.get_spar()])
		_says(h, route, wrong[3], "%s" % [wrong])
		h.check(route.world().get_node("Salvage/Bridge").collision_layer == 0, "%s can be walked on" % [wrong])
		# Hauled back it stands as it stood, and the right way still works from there.
		await route.use("Haul the hull back")
		await route.still(salvage)
		h.check(salvage.get_spar() == 0, "hauling back left the spar at %d" % salvage.get_spar())
		if not wrong[0]:
			await route.go_to(322.0)
			await route.use("Lead the line under the anchor")
		if not wrong[1]:
			await route.go_to(384.0)
			await route.use("Make the line fast at the foot")
		await route.go_to(186.0)
		await route.use("Knock out the peg")
		await route.still(salvage)
		await h.steps(2)
		h.check(salvage.is_across(), "after %s the right way did not work" % [wrong])
		_says(h, route, "shore.spar_across", "the spar across")
		await h.unload_fixture()


func test_the_spar_is_walked_both_ways_and_the_rig_is_done_with(h) -> void:
	var route = await _start(h, SHORE)
	await route.cross_the_gully(false)
	h.check(route.stage("Salvage").has_brass(), "he has no brass")
	h.check(await route.go_to(300.0, 600), "he cannot walk back over the spar")
	for spot in [186.0, 262.0, 322.0, 386.0]:
		await route.go_to(spot)
		await h.steps(4)
		h.check(not route.prompt().visible or route.prompt().text.ends_with("Examine"), "at x=%.0f the rig still offers '%s'" % [spot, route.prompt().text])
	h.check(await route.go_to(700.0, 900), "he cannot walk on over the spar")


## ---- The hollow: the beam and two stones ----


func test_the_beam_as_he_finds_it_is_no_way_over_and_the_mouth_is_shut(h) -> void:
	var route = await _start(h, ABYSS)
	await h.stand_at(route.player(), Vector2(2150, 46))
	h.check(await _push_on(h, route, KEY_D, 500) < 2290.0, "he got out of the hollow's far side, to %s" % route.player().global_position)
	h.check(await _push_on(h, route, KEY_A, 60) > 2126.0 or route.player().global_position.y < 40.0, "he walked through the shut mouth, to %s" % route.player().global_position)
	h.check(await route.go_to(2060.0, 600), "he cannot climb back out of the hollow")


## One stone pushed all the way is not enough: the sill gives a little and says so. It can be rolled back for the other.
func test_one_stone_alone_does_not_open_the_mouth_and_can_be_rolled_back(h) -> void:
	var route = await _start(h, ABYSS)
	var balance: Node = route.stage("Balance")
	await route.go_to(2030.0, 6000)
	await route.climb_to_prompt(KEY_D, "Push the stone off", 600)
	await route.use("Push the stone off")
	await h.steps(2)
	_says(h, route, "abyss.beam_falls", "the near stone down")
	await route.still(balance)
	h.check(balance.get_tilt() < 0, "under the near stone the beam lies at %d" % balance.get_tilt())
	for i in 2:
		await route.go_to(route.stage("Balance/NearStone").position.x - 12.0, 300)
		await route.use("Push the stone right")
		await h.steps(2)
		if i == 1:
			_says(h, route, "abyss.sill_gives", "one stone at the sill")
		await route.still(balance)
	h.check(balance.get_tilt() > 0 and not balance.is_open(), "one stone at the sill: tilt %d, open %s" % [balance.get_tilt(), balance.is_open()])
	h.check(route.stage("Balance/Door").collision_layer == 1, "one stone opened the mouth")
	for i in 2:
		await route.go_to(route.stage("Balance/NearStone").position.x + 14.0, 300)
		await route.use("Push the stone left")
		await route.still(balance)
	h.check(balance.get_tilt() < 0, "the stone did not roll back: tilt %d" % balance.get_tilt())


func test_both_stones_at_the_sill_open_the_mouth_and_it_stays_open(h) -> void:
	var route = await _start(h, ABYSS)
	var balance: Node = route.stage("Balance")
	var opened := [0]
	balance.opened.connect(func() -> void: opened[0] += 1)
	await route.open_the_hollow()
	await h.steps(2)
	h.check(opened[0] == 1, "it opened %d times" % opened[0])
	_says(h, route, "abyss.sill_opens", "both stones at the sill")
	await route.go_under()
	h.check(route.player().global_position.y > 100.0, "he is not under the seabed: %s" % route.player().global_position)
	h.check(route.director().get_waypoint() == HALL, "at waypoint %d" % route.director().get_waypoint())
	h.check(await route.go_to(2150.0, 600), "he cannot walk back up into the hollow")
	h.check(await route.go_to(2060.0, 600), "he cannot climb back out of the hollow")


## ---- The temple: the water ----


## Each stone's three faces send the water somewhere to be seen, and only one way of setting them raises the weight.
func test_the_water_goes_where_the_stones_send_it_and_only_the_well_opens_the_door(h) -> void:
	var route = await _start(h, ABYSS, HALL)
	var temple: Node = route.stage("Temple")
	h.check(temple.get_outlet() == 0 and not temple.is_solved(), "it starts at outlet %d" % temple.get_outlet())
	await h.wait_until(func() -> bool: return temple.get_level(0) > 0.95, 600, "the first basin to be full")
	h.check(not route.world().get_node("Temple/DrownedClue").is_available(), "the drowned carving can be read under water")
	await route.go_to(1862.0, 600)
	await route.use("Turn the stone")
	await h.wait_until(func() -> bool: return temple.get_level(0) < 0.05, 900, "the first basin to drain")
	h.check(route.world().get_node("Temple/DrownedClue").is_available(), "the drained basin shows nothing")
	h.check(temple.get_outlet() == 1, "past the first stone the water is at outlet %d" % temple.get_outlet())
	await route.go_to(1626.0, 1200)
	await h.wait_until(route.player().is_on_floor, 200, "a ledge")
	await route.go_to(1590.0, 200)
	await route.go_to(1624.0, 200)
	for i in 2:
		await route.use("Turn the stone")
		await h.steps(20)
	h.check(temple.get_outlet() == 2, "past the second stone the water is at outlet %d" % temple.get_outlet())
	await h.wait_until(func() -> bool: return temple.get_level(2) > 0.95, 900, "the bowl to fill")
	await h.steps(5)
	h.check(route.world().get_node("Temple/BowlClue").is_available(), "the lid still hides what is in the bowl")
	h.check(not temple.is_solved() and route.stage("Temple/Door").collision_layer == 1, "the door opened for the bowl")
	await route.go_to(1590.0, 300)
	await route.go_to(1956.0, 1200)
	for i in 2:
		await route.use("Turn the stone")
		await h.steps(20)
	h.check(temple.get_outlet() == 3, "past the third stone the water is at outlet %d" % temple.get_outlet())
	await h.wait_until(temple.is_solved, 600, "the weight to rise")
	await h.steps(2)
	_says(h, route, "abyss.counterweight", "the weight up")
	h.check(route.director().get_waypoint() == GALLERY, "at waypoint %d" % route.director().get_waypoint())
	await h.wait_until(func() -> bool: return route.stage("Temple/Door").collision_layer == 0, 300, "the door")


## The lift is the short way between the hall and the seabed, both ways, and never comes down on him.
func test_the_lift_carries_him_up_and_down_and_waits_while_he_is_under_it(h) -> void:
	var route = await _start(h, ABYSS, GALLERY)
	var temple: Node = route.stage("Temple")
	var body: CharacterBody2D = route.player()
	await h.stand_at(body, Vector2(2312, 236))
	await route.use("Lean on the counterweight's chain")
	await h.wait_until(func() -> bool: return not temple.is_lift_moving(), 900, "the lift to arrive")
	await h.steps(10)
	h.check(absf(body.global_position.y) < 2.0 and body.is_on_floor(), "up on the lift he is at %s" % body.global_position)
	await route.use("Lean on the counterweight's chain")
	await h.wait_until(func() -> bool: return not temple.is_lift_moving(), 900, "the lift to go down")
	await h.steps(10)
	h.check(body.global_position.y > 230.0, "down on the lift he is at %s" % body.global_position)
	# Sent up without him, and called again while he stands under it.
	await route.use("Lean on the counterweight's chain")
	h.send(h.key_event(KEY_D, true))
	await h.steps(30)
	h.send(h.key_event(KEY_D, false))
	await h.wait_until(func() -> bool: return not temple.is_lift_moving(), 900, "the lift to go up alone")
	await h.stand_at(body, Vector2(2312, 238))
	await route.use("Lean on the counterweight's chain")
	await h.steps(240)
	h.check(body.global_position.y > 230.0 and body.is_on_floor(), "the lift came down on him: %s" % body.global_position)
	await route.go_to(2360.0, 200)
	await h.wait_until(func() -> bool: return not temple.is_lift_moving(), 900, "the lift to come down once he is clear")


## ---- The procession: his shadow ----


## The same prompt wherever his shadow falls, and three different ways of being wrong, each shown and said.
func test_the_wall_shows_why_it_refuses_him_and_takes_him_only_facing_the_others(h) -> void:
	var route = await _start(h, ABYSS, GALLERY)
	var rite: Node = route.stage("Rite")
	var body: CharacterBody2D = route.player()
	var answers := []
	rite.answered.connect(func(answer: int) -> void: answers.append(answer))
	await h.stand_at(body, Vector2(2740, -2))
	await route.use("Set the light and the brass here")
	h.check(rite.get_light() == 0, "the light is on stand %d" % rite.get_light())
	h.check(not route.world().get_node("Player/Visual/Lantern").visible, "he still has the light he set down")
	for wrong in [[2780.0, -1, 1, "abyss.shadow_misplaced"], [2811.0, 1, 3, "abyss.shadow_walks_on"]]:
		await h.stand_at(body, Vector2(wrong[0], -2))
		await _face(h, route, wrong[1])
		await route.use("Stand for the carving")
		await h.steps(2)
		h.check(answers.back() == wrong[2], "at %s the wall answered %s" % [wrong, answers])
		_says(h, route, wrong[3], "%s" % [wrong])
		h.check(route.stage("Rite/Seal").collision_layer == 1, "%s opened the way" % [wrong])
		await h.wait_until(func() -> bool: return not rite.is_answering(), 200, "the wall to finish")
	# Taken back, and set behind the broken pillar, whose shadow lies over the place.
	await h.stand_at(body, Vector2(2740, -2))
	await route.use("Take back the light")
	h.check(rite.get_light() == -1 and route.world().get_node("Player/Visual/Lantern").visible, "he did not get his light back")
	await h.stand_at(body, Vector2(2980, -2))
	await route.use("Set the light and the brass here")
	h.check(rite.get_light() == 1, "the light is on stand %d" % rite.get_light())
	var in_place := func() -> bool: return absf(route.world().get_node("Rite/Clip/Shadow").position.x - 2854.0) < 4.0
	h.send(h.key_event(KEY_A, true))
	await h.wait_until(in_place, 200, "his shadow to come to the place from the pillar's side")
	h.send(h.key_event(KEY_A, false))
	await h.steps(6)
	await route.use("Stand for the carving")
	await h.steps(2)
	h.check(answers.back() == 2, "behind the pillar the wall answered %s" % [answers])
	_says(h, route, "abyss.shadow_obstructed", "behind the pillar")
	h.check(rite.get_misses() == 3, "it counts %d misses" % rite.get_misses())
	await h.wait_until(func() -> bool: return not rite.is_answering(), 200, "the wall to finish")
	await h.steps(2)
	h.check(route.world().get_node("Rite/Hint").visible, "after three misses there is no picture of who stands there")
	await h.stand_at(body, Vector2(2980, -2))
	await route.use("Take back the light")
	await h.stand_at(body, Vector2(2740, -2))
	await route.use("Set the light and the brass here")
	await h.stand_at(body, Vector2(2811, -2))
	await _face(h, route, -1)
	await route.use("Stand for the carving")
	await h.steps(2)
	h.check(rite.is_taken() and answers.back() == 4, "the wall answered %s" % [answers])
	_says(h, route, "abyss.place_taken", "taken")
	h.check(route.world().get_node("Player/Visual/Lantern").visible, "he went on without his light")
	await h.wait_until(rite.is_seal_down, 200, "the stone to go down")
	h.check(await route.go_to(3100.0, 900), "the way on is still shut")
	h.check(await route.go_to(2700.0, 900), "the way back is shut")


func test_the_stone_past_the_carving_stops_every_jump_and_never_shuts_him_in(h) -> void:
	var route = await _start(h, ABYSS, GALLERY)
	for from in [Vector2(2960, -2), Vector2(2940, -38), Vector2(3020, -16)]:
		await h.stand_at(route.player(), from)
		var farthest: float = await _push_on(h, route, KEY_D, 260)
		h.check(farthest < 3036.0 and farthest > 3020.0, "from %s he got to x=%.1f" % [from, farthest])
		h.check(await route.go_to(2700.0, 900), "from %s he cannot go back" % from)


func test_walking_away_takes_the_light_with_him(h) -> void:
	var route = await _start(h, ABYSS, GALLERY)
	await h.stand_at(route.player(), Vector2(2740, -2))
	await route.use("Set the light and the brass here")
	await route.go_to(2630.0, 300)
	await h.steps(4)
	h.check(route.stage("Rite").get_light() == -1 and route.world().get_node("Player/Visual/Lantern").visible, "his light stayed behind")


## ---- The Monolith's image ----


## Pressed too soon, each stone sends the light down the image, and it stops at the first line that does not run on.
func test_a_broken_image_shows_where_it_breaks_and_the_stones_wait_for_it(h) -> void:
	var route = await _start(h, MONOLITH)
	var panels: Node = route.stage("Monolith/Panels")
	var puzzle: Node = route.stage("Monolith/Puzzle")
	var broken := []
	panels.broken.connect(func(at: int) -> void: broken.append(at))
	for step in [["mural.breaks_at_the_water", 3864.0, 2], ["mural.breaks_at_the_figures", 3898.0, 3], ["mural.breaks_at_the_eye", 3932.0, 1]]:
		await route.go_to(4170.0, 900)
		await route.press_stone("Press the wave stone")
		await h.steps(2)
		_says(h, route, step[0], step[0])
		h.check(puzzle.get_progress() == 0 and not puzzle.is_rejecting(), "%s: the press reached the stones' own rule" % step[0])
		await h.wait_until(func() -> bool: return not panels.is_running(), 300, "the light to stop")
		await route.go_to(step[1], 900)
		for turn in step[2]:
			await route.use("Turn the panel")
	h.check(broken == [0, 1, 2], "it broke at %s" % [broken])
	h.check(panels.is_whole(), "it still breaks at %d" % panels.get_first_break())
	await route.go_to(4170.0, 900)
	await route.press_stone("Press the wave stone")
	h.check(puzzle.get_progress() == 1, "the first stone does not light under the whole image")
	h.check(route.director().get_waypoint() == MURAL, "at waypoint %d" % route.director().get_waypoint())


## Two quick presses are two turns of one panel. While a panel rested between turns, the second went to its neighbour.
func test_quick_presses_turn_only_the_panel_he_stands_at(h) -> void:
	var route = await _start(h, MONOLITH)
	var panels: Node = route.stage("Monolith/Panels")
	for i in 3:
		for off in [-10.0, 0.0, 10.0]:
			await h.stand_at(route.player(), Vector2([3864.0, 3898.0, 3932.0][i] + off, -2))
			var before := [panels.get_turns(0), panels.get_turns(1), panels.get_turns(2)]
			for press in 3:
				await h.tap_key(KEY_E)
			before[i] = (before[i] + 3) % 4
			var after := [panels.get_turns(0), panels.get_turns(1), panels.get_turns(2)]
			h.check(after == before, "three presses %.0f px from panel %d gave %s, not %s" % [off, i, after, before])


## ---- Checkpoints ----


## Every place he can be started from: where he stands, what is done, and that it is a place he can go on from.
func test_each_waypoint_is_saved_and_continued_from_with_what_came_before_it_done(h) -> void:
	for entry in [[ABYSS, HALL, "hall", 1996.0, 1], [ABYSS, GALLERY, "gallery", 2256.0, 2], [MONOLITH, MURAL, "mural", 3968.0, 4]]:
		var text: String = (ABYSS_SAVE if entry[0] == ABYSS else MONOLITH_SAVE) + "waypoint=%s\n" % entry[2]
		h.write_storage_file(SAVE_FILE, text.to_utf8_buffer())
		await h.load_main_fixture("res://scenes/ui/title.tscn")
		await h.steps(3)
		await h.tap_key(KEY_ENTER)
		await h.wait_for_scene("GameSession")
		var route = RoutePlayer.new(h)
		await h.landed_on_floor(route.player())
		await h.steps(20)
		for round in 2:
			var what := "%s, %s" % [entry[2], "restarted" if round == 1 else "continued"]
			h.check(route.director().get_beat() == entry[0] and route.director().get_waypoint() == entry[1], "%s: at %d, %d" % [what, route.director().get_beat(), route.director().get_waypoint()])
			h.check_near(route.player().global_position.x, entry[3], 2.0, "%s: x" % what)
			h.check(route.player().is_control_enabled(), "%s: control is locked" % what)
			h.check(not route.caption().visible, "%s: it says '%s'" % [what, route.caption().text])
			var done := [route.stage("Balance").is_open(), route.stage("Temple").is_solved(), route.stage("Rite").is_taken(), route.stage("Monolith/Panels").is_whole()]
			h.check(done == [0, 1, 2, 3].map(func(i: int) -> bool: return i < entry[4]), "%s: done %s" % [what, done])
			h.check(route.stage("Salvage").has_brass(), "%s: he has no brass" % what)
			route.pause_menu().restart_checkpoint()
			await h.steps(20)
		h.check(h.read_storage_file(SAVE_FILE) == text, "%s: the save became %s" % [entry[2], h.read_storage_file(SAVE_FILE)])
		await h.unload_fixture()


## Going back over ground he has covered never takes a checkpoint away, and a fall puts him at the last.
func test_going_back_keeps_the_last_checkpoint(h) -> void:
	var route = await _start(h, ABYSS, GALLERY)
	await h.stand_at(route.player(), Vector2(1996, 128))
	await h.stand_at(route.player(), Vector2(760, -2))
	h.check(route.director().get_waypoint() == GALLERY, "going back left him at waypoint %d" % route.director().get_waypoint())
	h.check(h.read_storage_file(SAVE_FILE).is_empty(), "going back saved %s" % h.read_storage_file(SAVE_FILE))
	route.player().teleport(Vector2(760, 446))
	await h.steps(30)
	h.check_near(route.player().global_position.x, 2256.0, 2.0, "x after a fall")


## ---- The flight ----


## The sea takes the ways he opened: the beam is level under water, the parapet is down, and the hall is a dead end whose
## lift comes for him by itself.
func test_the_way_back_is_changed_and_the_hall_lifts_him_out_of_it(h) -> void:
	var route = await _start(h, AWAKENED)
	await h.stand_at(route.player(), Vector2(4420, -2))
	await h.wait_until(route.director().is_cinematic_active, 20, "the reveal to start")
	route.director().finalize_cinematic(route.director().get_generation())
	await h.steps(10)
	h.check(route.director().get_beat() == 5, "at beat %d" % route.director().get_beat())
	h.check(route.stage("Parapet").collision_layer == 0 and not route.stage("Parapet").visible, "the parapet still stands")
	h.check(route.stage("Balance/Rising").visible and route.stage("Temple/Rising").visible, "no water in the hollow or the hall")
	h.check(route.stage("Temple/Door").collision_layer == 1, "the inner door is open")
	await h.steps(90)
	h.check(absf(route.stage("Balance/Beam").rotation) < 0.02, "the beam lies at %.2f" % route.stage("Balance/Beam").rotation)
	# Down in the hall, with nothing pressed.
	await h.stand_at(route.player(), Vector2(2360, 238))
	await route.go_to(2312.0, 200)
	await h.wait_until(func() -> bool: return route.player().global_position.y < 1.0, 600, "the lift to bring him up")
	h.check(await route.go_to(2060.0, 900), "he cannot get across from the lift, at %s" % route.player().global_position)


## The sea is only ever a little way behind, and it comes on for anyone who stops, above ground or under it.
func test_stopping_anywhere_on_the_way_back_ends_the_same_way_after_time_to_breathe(h) -> void:
	for spot in [Vector2(3200, -2), Vector2(2420, 198), Vector2(2150, 238), Vector2(1900, -2)]:
		var route = await _start(h, AWAKENED)
		await h.stand_at(route.player(), Vector2(4420, -2))
		await h.wait_until(route.director().is_cinematic_active, 20, "the reveal to start")
		route.director().finalize_cinematic(route.director().get_generation())
		await h.steps(200)
		await h.stand_at(route.player(), spot)
		var stood := [0]
		h.check(await h.wait_until(func() -> bool:
			stood[0] += 1
			return route.director().get_beat() == 6, 60 * 25, "the sea to reach %s" % spot), "at %s the sea never came" % spot)
		h.check(stood[0] > 60 * 8, "at %s the sea gave him %.1f s" % [spot, stood[0] / 60.0])
		await h.unload_fixture()
