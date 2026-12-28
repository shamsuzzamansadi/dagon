extends SceneTree
## Plays the way from the lifeboat to the ending as RoutePlayer does and saves a screen at each step of it. Evidence, not
## a test. With a window (a private display only), it saves pictures; headless it only reports.
## DAGON_STORAGE_DIR=<dagon-test-dir> godot --path project --fixed-fps 60 --script res://tests/capture_journey.gd -- <output dir> [from beat] [waypoint] [last part] [high]

const Harness := preload("res://tests/harness.gd")
const RoutePlayer := preload("res://tests/route_player.gd")

var _out := ""
var _count := 0
var _begun := 0
var h
var route


func _initialize() -> void:
	_run()


func _run() -> void:
	var arguments := OS.get_cmdline_user_args()
	_out = arguments[0]
	DirAccess.make_dir_recursive_absolute(_out)
	await process_frame
	h = Harness.new(self)
	route = RoutePlayer.new(h)
	var beat := int(arguments[1]) if arguments.size() > 1 else 0
	var waypoint := int(arguments[2]) if arguments.size() > 2 else 0
	var session: Node = (load("res://scenes/level/game.tscn") as PackedScene).instantiate()
	session.set_start(beat, true, false)
	session.set_start_waypoint(waypoint)
	await h.load_with(session, true)
	await h.wait_for_control(route.player())
	_begun = Engine.get_physics_frames()
	_watch()
	if beat == 0:
		await _part("shore", func() -> void: await route.cross_the_gully())
	if beat <= 1 and waypoint < 1:
		await _part("hollow", func() -> void: await route.open_the_hollow())
		await _part("under", func() -> void: await route.go_under())
	if beat <= 1 and waypoint < 2:
		await _part("temple", func() -> void: await route.turn_the_water())
	if beat <= 1:
		await _part("rite", func() -> void: await route.fill_the_place())
	if beat <= 2 and waypoint < 3:
		await _part("image", func() -> void: await route.mend_the_image())
	if beat <= 2:
		await _part("stones", func() -> void: await route.press_the_stones())
	await _part("reveal", func() -> void:
		await route.wait_for_control()
		await route.walk_into_the_reveal()
		await route.wait_for_control(1500))
	await _part("flight", func() -> void: await route.flee_left(arguments.has("high")))
	quit(0 if h.failures.is_empty() else 1)


func _part(part: String, act: Callable) -> void:
	var from := Engine.get_physics_frames()
	var failed: int = h.failures.size()
	_shot(part + "-before")
	await act.call()
	_shot(part + "-after")
	print("PART %s %.1fs at %s total %.1fs" % [part, (Engine.get_physics_frames() - from) / 60.0, route.player().global_position, (Engine.get_physics_frames() - _begun) / 60.0])
	for i in range(failed, h.failures.size()):
		print("     ", h.failures[i])
	if h.failures.size() > failed or OS.get_cmdline_user_args().has(part):
		quit(0 if h.failures.is_empty() else 1)
		await create_timer(100.0).timeout


## A picture every two seconds of play, whatever is going on.
func _watch() -> void:
	while true:
		await h.steps(120)
		if h.failures.size() > 0:
			return
		_shot("t%05d" % int((Engine.get_physics_frames() - _begun) / 60.0))


func _shot(shot: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	_count += 1
	root.get_texture().get_image().save_png(_out.path_join("%03d-%s.png" % [_count, shot]))
