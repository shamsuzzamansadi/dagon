extends SceneTree
## What the game does for someone who never looks: walks one way, hops when stopped, and presses Interact at prompts.
## Not a test: it reports where each kind of run is stopped, and by what. Headless and at a fixed rate it takes seconds.
## godot --headless --path project --fixed-fps 60 --script res://tests/naive_run.gd -- <kind> [from beat] [waypoint]
##   once    walks right, and presses each prompt once
##   again   the same, and presses a prompt again each time it is offered, up to eight times at one spot
##   shuttle the same as once, but turns back at every stop, and presses everything again on each pass
##   random  walks and presses as chance has it, with the seed given fourth
## It counts what is solved, and stops at the reveal or after its time.

const Harness := preload("res://tests/harness.gd")
const RoutePlayer := preload("res://tests/route_player.gd")
const SECONDS := {"once": 180, "again": 600, "shuttle": 900, "random": 900}

var h
var route
var _from := 0
var _solved := {}


func _initialize() -> void:
	_run()


func _run() -> void:
	var arguments := OS.get_cmdline_user_args()
	var kind := arguments[0]
	var beat := int(arguments[1]) if arguments.size() > 1 else 0
	var waypoint := int(arguments[2]) if arguments.size() > 2 else 0
	seed(int(arguments[3]) if arguments.size() > 3 else 1)
	await process_frame
	h = Harness.new(self)
	route = RoutePlayer.new(h)
	var session: Node = (load("res://scenes/level/game.tscn") as PackedScene).instantiate()
	session.set_start(beat, true, false)
	session.set_start_waypoint(waypoint)
	await h.load_with(session, true)
	await h.wait_for_control(route.player())
	_from = Engine.get_physics_frames()
	_note()
	var began := _solved.duplicate()
	var body: CharacterBody2D = route.player()
	var direction := 1
	var pressed := {}
	var stalled := 0
	var last_x := body.global_position.x
	var farthest := last_x
	var held: Key = KEY_D
	h.send(h.key_event(held, true))
	while _seconds() < SECONDS[kind] and route.director().get_beat() < 4:
		await h.steps(1)
		_note()
		farthest = maxf(farthest, body.global_position.x)
		var focus: Node = body.get_node("Interactor").get_focus()
		if focus != null and focus.is_available() and route.prompt().visible:
			var key := "%s@%d" % [focus.interaction_id, int(body.global_position.x / 12.0)] if kind == "again" else str(focus.interaction_id)
			var limit: int = {"once": 1, "again": 8, "shuttle": 1, "random": 1000000}[kind]
			if pressed.get(key, 0) < limit and (kind != "random" or randf() < 0.08):
				pressed[key] = pressed.get(key, 0) + 1
				h.send(h.key_event(held, false))
				await h.tap_key(KEY_E)
				await h.steps(30 if kind == "random" else 80)
				h.send(h.key_event(held, true))
		stalled = stalled + 1 if absf(body.global_position.x - last_x) < 0.2 else 0
		last_x = body.global_position.x
		var turn := false
		if stalled > 0 and stalled % 40 == 6 and body.is_on_floor():
			h.send(h.key_event(KEY_SPACE, true))
			await h.steps(14)
			h.send(h.key_event(KEY_SPACE, false))
		if kind == "shuttle" and stalled > 200:
			turn = true
		if kind == "random":
			if body.is_on_floor() and randf() < 0.01:
				h.send(h.key_event(KEY_SPACE, true))
				await h.steps(14)
				h.send(h.key_event(KEY_SPACE, false))
			turn = randf() < 0.006
		if turn:
			direction = -direction
			pressed.clear()
			stalled = 0
			h.send(h.key_event(held, false))
			held = KEY_D if direction > 0 else KEY_A
			h.send(h.key_event(held, true))
	h.send(h.key_event(held, false))
	for name: String in began:
		_solved.erase(name)
	print("NAIVE %s from %d/%d: %.0fs, stopped at %s, farthest x %.0f, beat %d, solved %s" % [kind + (" " + arguments[3] if arguments.size() > 3 else ""), beat, waypoint, _seconds(), body.global_position.round(), farthest, route.director().get_beat(), _solved])
	quit(0)


func _seconds() -> float:
	return (Engine.get_physics_frames() - _from) / 60.0


func _note() -> void:
	for pair: Array in [["spar", route.stage("Salvage").is_across()], ["beam", route.stage("Balance").is_open()], ["water", route.stage("Temple").is_solved()], ["place", route.stage("Rite").is_taken()], ["image", route.stage("Monolith/Panels").is_whole()], ["stones", route.director().get_beat() >= 3]]:
		if pair[1] and not _solved.has(pair[0]):
			_solved[pair[0]] = int(_seconds())
