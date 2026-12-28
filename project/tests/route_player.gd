extends RefCounted
## Plays the game the way a person does. Everything it does is a real key event. Everything it decides comes from
## what a player can see: where the sailor stands, what the prompt says, and what the menus show.

var h
var captions := {}
## When set, every line examined is let run to its end, spoken or read, before walking on: how a careful player plays,
## and what a recording of the mix needs. The tests leave it off.
var read_through := false


func _init(harness) -> void:
	h = harness


func session() -> Node:
	return h.tree.current_scene


func world() -> Node:
	return session().get_world()


func player() -> CharacterBody2D:
	return world().get_node("Player")


func director() -> Node:
	return session().get_director()


func prompt() -> Label:
	return world().get_node("Hud/Prompt")


func caption() -> Label:
	return world().get_node("Hud/Caption")


func pause_menu() -> Control:
	return session().get_node("PauseLayer/PauseMenu")


## New Game from the main menu: How to Play, Begin, the prologue skipped, and the sailor on his feet.
func start_new_game() -> void:
	await h.tap_key(KEY_ENTER)
	h.check(h.is_introduction(h.tree.current_scene), "New Game showed no introduction")
	await h.tap_key(KEY_ENTER)
	await h.wait_for_scene("GameSession")
	h.check(h.introductions_begun == 0, "Begin did not leave the introduction")
	h.check(not h.tree.paused and not pause_menu().is_open(), "the game began paused")
	await h.landed_on_floor(player())
	await h.wait_for_control(player())


## Holds a key until the condition holds, hopping when the sailor is blocked, as anyone would. With examine on, it
## stops to read everything that offers a prompt, once each.
func walk(key: Key, reached: Callable, max_steps: int, examine := false) -> bool:
	var body := player()
	var last_x := body.global_position.x
	var stalled := 0
	h.send(h.key_event(key, true))
	for i in max_steps:
		await h.steps(1)
		if reached.call():
			h.send(h.key_event(key, false))
			await h.steps(1)
			return true
		if examine and prompt().visible:
			var focus: Node = body.get_node("Interactor").get_focus()
			if focus != null and focus.is_available() and focus.prompt == "Examine" and not captions.has(focus.interaction_id):
				h.send(h.key_event(key, false))
				await h.tap_key(KEY_E)
				# A story moment being spoken is cut short by the first press, and the second examines.
				if caption().text != focus.caption or not caption().visible:
					await h.tap_key(KEY_E)
				captions[focus.interaction_id] = caption().text
				if read_through:
					await h.wait_until(func() -> bool: return not caption().visible, 60 * 30, "the line to end")
				h.send(h.key_event(key, true))
				last_x = body.global_position.x
				stalled = 0
				continue
		stalled = stalled + 1 if absf(body.global_position.x - last_x) < 0.2 else 0
		last_x = body.global_position.x
		if stalled >= 6 and body.is_on_floor():
			h.send(h.key_event(KEY_SPACE, true))
			await h.steps(12)
			h.send(h.key_event(KEY_SPACE, false))
			stalled = 0
	h.send(h.key_event(key, false))
	h.fail("walking did not arrive, at x=%.1f, control %s, on floor %s, beat %d, cinematic %s, paused %s, time scale %.2f" % [body.global_position.x, body.is_control_enabled(), body.is_on_floor(), director().get_beat(), director().is_cinematic_active(), h.tree.paused, Engine.time_scale])
	return false


func walk_to_prompt(key: Key, text: String, max_steps: int, examine := false) -> bool:
	return await walk(key, func() -> bool: return prompt().visible and prompt().text.ends_with(text), max_steps, examine)


## Holds a key and hops each time the sailor stands on something, until the prompt shows: climbing ledges.
func climb_to_prompt(key: Key, text: String, max_steps: int) -> bool:
	var body := player()
	h.send(h.key_event(key, true))
	for i in max_steps:
		if prompt().visible and prompt().text.ends_with(text):
			h.send(h.key_event(key, false))
			await h.steps(1)
			return true
		if body.is_on_floor():
			h.send(h.key_event(KEY_SPACE, true))
			await h.steps(16)
			h.send(h.key_event(KEY_SPACE, false))
		await h.steps(1)
	h.send(h.key_event(key, false))
	h.fail("climbing did not reach '%s', at %s" % [text, body.global_position])
	return false


func stage(stage_name: String) -> Node:
	return world().get_node(stage_name)


## Toward a place, whichever way it is, hopping when something is in the way.
func go_to(x: float, max_steps := 1500, examine := false) -> bool:
	var body := player()
	var rightward := body.global_position.x < x
	return await walk(KEY_D if rightward else KEY_A, func() -> bool: return body.global_position.x >= x if rightward else body.global_position.x <= x, max_steps, examine)


func offers(text: String) -> bool:
	var focus: Node = player().get_node("Interactor").get_focus()
	return focus != null and focus.is_available() and prompt().visible and prompt().text.ends_with(text)


## Presses once what is offered here, once it is.
func use(text: String, max_wait := 200) -> bool:
	if not await h.wait_until(func() -> bool: return offers(text), max_wait, "'%s' to be offered at %s (it says '%s')" % [text, player().global_position, prompt().text]):
		return false
	await h.tap_key(KEY_E)
	return true


func still(node: Node) -> void:
	await h.wait_until(func() -> bool: return not node.is_moving(), 200, "%s to come to rest" % node.name)


## The Shore's line: over the timber and to the head as he finds it, then as it has to be. With a mistake, he knocks the
## chock out first and sees what the line does as it is.
func cross_the_gully(mistake := true, examine := false) -> void:
	var salvage := stage("Salvage")
	if mistake:
		await go_to(180.0, 400, examine)
		await use("Knock out the peg")
		await still(salvage)
		h.check(salvage.get_spar() == 1, "the line as he finds it leaves the spar at %d" % salvage.get_spar())
	await go_to(322.0, 1200, examine)
	await use("Lead the line under the anchor")
	await go_to(384.0, 600, examine)
	await use("Make the line fast at the foot")
	await go_to(186.0, 1200)
	await use("Knock out the peg")
	await still(salvage)
	h.check(salvage.is_across(), "the spar did not go across")
	await go_to(598.0, 1500, examine)
	await use("Pull the brass loose")


## The hollow: the near stone off its ledge, up the beam, the far stone down, and both together at the sill.
func open_the_hollow(examine := false) -> void:
	var balance := stage("Balance")
	await go_to(2030.0, 6000, examine)
	await climb_to_prompt(KEY_D, "Push the stone off", 600)
	await use("Push the stone off")
	await still(balance)
	await go_to(2262.0, 600)
	await hop_until(KEY_D, func() -> bool: return player().is_on_floor() and player().global_position.y < -48.0 and player().global_position.x > 2300.0, 200)
	await go_to(2314.0, 200)
	await use("Push the stone off")
	await still(balance)
	h.check(balance.get_tilt() == 0, "with a stone at either end the beam lies at %d" % balance.get_tilt())
	await go_to(2160.0, 600)
	for i in 2:
		await go_to(stage("Balance/NearStone").position.x - 12.0, 200)
		await use("Push the stone right")
		await still(balance)
	h.check(balance.is_open(), "both stones at the sill did not open the way")


## Down the hollow's near side and through the mouth to the gallery.
func go_under() -> void:
	await go_to(2138.0, 600)
	await h.wait_until(player().is_on_floor, 100, "a peg")
	await go_to(2154.0, 200)
	await h.wait_until(func() -> bool: return player().is_on_floor() and player().global_position.y > 40.0, 300, "the hollow's floor")
	await h.wait_until(func() -> bool: return stage("Balance/Door").collision_layer == 0, 200, "the mouth to open")
	await go_to(2000.0, 600)


## The water's stones, each turned as often as the channels ask for from the gallery.
func turn_the_water(examine := false) -> void:
	var temple := stage("Temple")
	await go_to(1862.0, 600, examine)
	await use("Turn the stone")
	await go_to(1626.0, 1200)
	await h.wait_until(player().is_on_floor, 200, "a ledge")
	await go_to(1590.0, 200)
	await go_to(1624.0, 200)
	for i in 2:
		await use("Turn the stone")
		await h.steps(20)
	await go_to(1590.0, 300)
	await go_to(1956.0, 1200, examine)
	for i in 2:
		await use("Turn the stone")
		await h.steps(20)
	await h.wait_until(temple.is_solved, 400, "the counterweight to rise")
	await go_to(2150.0, 600)
	await h.wait_until(func() -> bool: return stage("Temple/Door").collision_layer == 0, 300, "the inner door")
	await go_to(2650.0, 1200, examine)


## The empty place: the light left of the carving, his shadow in the gap, and his face to those who walk toward him.
func fill_the_place(examine := false) -> void:
	var rite := stage("Rite")
	await go_to(2740.0, 1200, examine)
	await use("Set the light and the brass here")
	await go_to(2812.0, 300)
	await use("Stand for the carving")
	h.check(not rite.is_taken(), "facing the way they walk was taken for the answer")
	await h.wait_until(func() -> bool: return not rite.is_answering(), 200, "the wall to finish")
	await go_to(2811.0, 60)
	await use("Stand for the carving")
	h.check(rite.is_taken(), "facing them was not taken, misses %d" % rite.get_misses())
	await h.wait_until(rite.is_seal_down, 200, "the stone to go down")


## The Monolith's image, each square turned until its lines run on into the next.
func mend_the_image(examine := false) -> void:
	var panels := stage("Monolith/Panels")
	for i in 3:
		var stand: float = [3864.0, 3898.0, 3932.0][i]
		await go_to(stand, 3000, examine)
		for turn in 4:
			if panels.get_turns(i) == 0:
				break
			await use("Turn the panel")
			await h.steps(24)
	h.check(panels.is_whole(), "the image is still broken at %d" % panels.get_first_break())


## Holds a key, hopping only when on the ground, until the sailor is where the condition says: onto a shelf or a rock.
func hop_until(key: Key, reached: Callable, max_steps: int) -> bool:
	var body := player()
	h.send(h.key_event(key, true))
	for i in max_steps:
		if reached.call():
			h.send(h.key_event(key, false))
			await h.steps(12)
			return true
		if body.is_on_floor():
			h.send(h.key_event(KEY_SPACE, true))
			await h.steps(16)
			h.send(h.key_event(KEY_SPACE, false))
		await h.steps(1)
	h.send(h.key_event(key, false))
	h.fail("hopping did not arrive, at %s" % body.global_position)
	return false


func on_a_shelf() -> bool:
	return player().is_on_floor() and player().global_position.y < -30.0


## Under the second shelf to the rock at its far end, up, and back left along it past the statue to the third tablet.
func explore_the_second_shelf() -> void:
	var body := player()
	await walk(KEY_D, func() -> bool: return body.global_position.x > 3594.0 and body.is_on_floor(), 1200, true)
	await hop_until(KEY_A, on_a_shelf, 200)
	await walk(KEY_A, func() -> bool: return captions.has(&"tablet_eye"), 400, true)


## At the stone whose prompt is showing: waits for it to be ready, and presses.
func press_stone(text: String) -> void:
	await h.wait_until(func() -> bool:
		var focus: Node = player().get_node("Interactor").get_focus()
		return focus != null and focus.is_available() and prompt().text.ends_with(text), 90, "the stone '%s' to be ready" % text)
	await h.tap_key(KEY_E)


func wait_for_control(max_steps := 900) -> void:
	await h.wait_until(func() -> bool: return player().is_control_enabled() and not director().is_cinematic_active(), max_steps, "control to come back")
	await h.steps(4)


## From wherever the sailor is on the way to the stones: one wrong stone, one good one, then the rest.
func solve_with_one_mistake() -> void:
	await walk_to_prompt(KEY_D, "Press the kneeling stone", 4000, true)
	await press_stone("Press the kneeling stone")
	await h.steps(2)
	h.check(caption().text == "The stones grind and go dark.", "a wrong stone shows '%s'" % caption().text)
	await walk_to_prompt(KEY_D, "Press the wave stone", 400)
	await press_stone("Press the wave stone")
	await walk_to_prompt(KEY_A, "Press the kneeling stone", 400)
	await press_stone("Press the kneeling stone")
	await walk_to_prompt(KEY_D, "Press the eye stone", 300)
	await press_stone("Press the eye stone")


## The three stones, in the order the image gives them.
func press_the_stones() -> void:
	for text: String in ["Press the wave stone", "Press the kneeling stone", "Press the eye stone"]:
		await go_to({"Press the wave stone": 4170.0, "Press the kneeling stone": 3990.0, "Press the eye stone": 4080.0}[text], 600)
		await press_stone(text)


## Through the open gate and into the reveal.
func walk_into_the_reveal() -> void:
	await walk(KEY_D, func() -> bool: return not player().is_control_enabled(), 900)


## Back the way the sailor came, until the world ends for him. Down through the temple and up on the lift, or, with high,
## over the hole and up the broken wall to the ledge.
func flee_left(high := false) -> void:
	var over := func() -> bool: return not player().is_control_enabled()
	var body := player()
	await walk(KEY_A, func() -> bool: return over.call() or body.global_position.x < (2668.0 if high else 2330.0), 4000)
	if high and not over.call():
		await hop_until(KEY_A, func() -> bool: return over.call() or (body.is_on_floor() and body.global_position.y < -45.0), 900)
	elif not over.call():
		await go_to(2312.0, 60)
		await h.wait_until(func() -> bool: return over.call() or body.global_position.y < 1.0, 400, "the lift to bring him up")
	if not over.call():
		await walk(KEY_A, over, 4000)
