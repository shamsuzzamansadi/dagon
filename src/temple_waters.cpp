#include "temple_waters.hpp"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/sprite2d.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/print_string.hpp>

#include <algorithm>
#include <cmath>
#include <vector>

using namespace godot;

namespace dagon {

namespace {

// How long the water takes to reach the next length of channel.
constexpr float REACH_SECONDS = 0.3f;
constexpr float DOOR_SECONDS = 1.6f;
constexpr float DOOR_RISE = 64.0f;
constexpr float LID_FLOATS = 7.0f;
constexpr float LID_FALLS = 18.0f;
constexpr float WEIGHT_RISE = 40.0f;
constexpr float LIFT_TOP = 0.0f;
constexpr float LIFT_BOTTOM = 240.0f;
constexpr float LIFT_SPEED = 80.0f;
constexpr float FLOOD_LIFT_SPEED = 105.0f;
constexpr float SHAFT_LEFT = 2294.0f;
constexpr float SHAFT_RIGHT = 2330.0f;
// Below this he is on the hall's floor, and the gallery over his head is out of the light.
constexpr float HALL_FLOOR_FROM = 190.0f;

struct Basin {
	core::Outlet outlet;
	const char *surface;
};
constexpr Basin BASINS[] = {
	{ core::Outlet::Drowned, "Drowned/Water" },
	{ core::Outlet::Bowl, "Bowl/Water" },
	{ core::Outlet::Float, "Well/Water" },
};

const char *const LENGTHS[] = { "Flow/Spring", "Flow/FirstDrowned", "Flow/FirstOn", "Flow/SecondCrack", "Flow/SecondDrowned", "Flow/SecondOn", "Flow/ThirdBowl", "Flow/ThirdCrack", "Flow/ThirdWell" };

} // namespace

void TempleWaters::_bind_methods() {
	ClassDB::bind_method(D_METHOD("restore_solved"), &TempleWaters::restore_solved);
	ClassDB::bind_method(D_METHOD("flood"), &TempleWaters::flood);
	ClassDB::bind_method(D_METHOD("is_solved"), &TempleWaters::is_solved);
	ClassDB::bind_method(D_METHOD("get_outlet"), &TempleWaters::get_outlet);
	ClassDB::bind_method(D_METHOD("get_face", "stone"), &TempleWaters::get_face);
	ClassDB::bind_method(D_METHOD("get_level", "outlet"), &TempleWaters::get_level);
	ClassDB::bind_method(D_METHOD("get_lift"), &TempleWaters::get_lift);
	ClassDB::bind_method(D_METHOD("is_lift_moving"), &TempleWaters::is_lift_moving);
	ADD_SIGNAL(MethodInfo("solved"));
}

double TempleWaters::get_level(int p_outlet) const {
	return p_outlet >= 0 && p_outlet < static_cast<int>(core::OUTLETS) ? water_.level(static_cast<core::Outlet>(p_outlet)) : 0.0;
}

void TempleWaters::_ready() {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	for (const char *name : { "Stone0", "Stone1", "Stone2", "LiftTop", "LiftBottom" }) {
		listen(name, callable_mp(this, &TempleWaters::on_used));
	}
	show_water();
	place_lift();
}

void TempleWaters::on_used(const StringName &p_id) {
	if (p_id == StringName("lift_top") || p_id == StringName("lift_bottom")) {
		if (!water_.is_solved() || flooded_) {
			return;
		}
		// Standing on it he sends it away with him; from the other end he calls it.
		const float here = p_id == StringName("lift_top") ? 1.0f : 0.0f;
		lift_goal_ = lift_ == here ? 1.0f - here : here;
		play("LiftSound");
		return;
	}
	const int index = static_cast<int>(String(p_id).right(1).to_int());
	if (!water_.turn(static_cast<std::size_t>(index))) {
		return;
	}
	running_ = 0.0f;
	play("TurnSound");
	print_verbose("dagon: water stone=", index, " face=", get_face(index), " outlet=", get_outlet());
	show_water();
}

void TempleWaters::_physics_process(double p_delta) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	const float delta = static_cast<float>(p_delta);
	running_ += delta;
	if (water_.update(p_delta)) {
		print_verbose("dagon: the counterweight is up");
		answer("abyss.counterweight");
		play("DoorSound");
		shake(0.5f);
		lift_goal_ = 0.0f;
		emit_signal("solved");
	}
	if (!lid_off_ && water_.level(core::Outlet::Bowl) >= 0.95) {
		lid_off_ = true;
	}
	if (water_.is_solved() && door_ < 1.0f) {
		door_ = std::min(door_ + delta / DOOR_SECONDS, 1.0f);
		if (Node2D *door = part<Node2D>("Door/Drawn")) {
			door->set_position(Vector2(door->get_position().x, -DOOR_RISE * door_));
			door->set_visible(door_ < 1.0f);
		}
		if (door_ >= 1.0f) {
			set_solid("Door", false);
		}
	}
	update_lift(delta);
	show_water();
	const PlayerController *sailor = player();
	const bool below = sailor != nullptr && sailor->get_global_position().y > HALL_FLOOR_FROM;
	gloom_ += ((below ? 1.0f : 0.0f) - gloom_) * std::min(delta * 3.0f, 1.0f);
	show("Gloom", gloom_ > 0.01f, gloom_);
}

void TempleWaters::show_water() {
	std::vector<const char *> way{ "Flow/Spring" };
	if (water_.face(0) == 0) {
		way.push_back("Flow/FirstDrowned");
	} else {
		way.push_back("Flow/FirstOn");
		way.push_back(water_.face(1) == 0 ? "Flow/SecondCrack" : water_.face(1) == 1 ? "Flow/SecondDrowned" : "Flow/SecondOn");
		if (water_.face(1) == 2) {
			way.push_back(water_.face(2) == 0 ? "Flow/ThirdBowl" : water_.face(2) == 1 ? "Flow/ThirdCrack" : "Flow/ThirdWell");
		}
	}
	for (const char *length : LENGTHS) {
		const auto found = std::find(way.begin(), way.end(), length);
		const float order = static_cast<float>(found - way.begin());
		show(length, found != way.end() && running_ >= (order - 1.0f) * REACH_SECONDS);
	}
	for (int i = 0; i < static_cast<int>(core::DIVERTERS); i++) {
		const String name = String("Stone") + String::num_int64(i);
		if (Sprite2D *stone = Object::cast_to<Sprite2D>(get_node_or_null(name + String("/Drawn")))) {
			stone->set_frame(get_face(i));
		}
		if (Interactable *stone = Object::cast_to<Interactable>(get_node_or_null(name))) {
			stone->set_enabled(!water_.is_solved());
		}
	}
	for (const Basin &basin : BASINS) {
		if (Node2D *surface = part<Node2D>(basin.surface)) {
			const float level = static_cast<float>(water_.level(basin.outlet));
			surface->set_visible(level > 0.02f);
			surface->set_scale(Vector2(1, std::max(level, 0.01f)));
		}
	}
	if (Node2D *weight = part<Node2D>("Well/Weight")) {
		const float level = static_cast<float>(water_.level(core::Outlet::Float));
		weight->set_position(Vector2(weight->get_position().x, -std::round(WEIGHT_RISE * level * level)));
	}
	if (Node2D *lid = part<Node2D>("Bowl/Lid")) {
		// It floats off the rim, and goes over the side.
		const float level = lid_off_ ? 1.0f : static_cast<float>(water_.level(core::Outlet::Bowl));
		const float over = std::max(level - 0.6f, 0.0f) / 0.4f;
		lid->set_position(Vector2(std::round(47.0f * over), std::round(-LID_FLOATS * std::min(level / 0.6f, 1.0f) + (LID_FLOATS + LID_FALLS) * over * over)));
	}
	offer("DrownedClue", water_.level(core::Outlet::Drowned) < 0.05);
	offer("BowlClue", lid_off_);
	offer("LiftTop", water_.is_solved() && !is_lift_moving() && !flooded_);
	offer("LiftBottom", water_.is_solved() && !is_lift_moving() && !flooded_);
}

bool TempleWaters::sailor_in_shaft(bool p_beneath) const {
	const PlayerController *sailor = player();
	if (sailor == nullptr) {
		return false;
	}
	const Vector2 feet = sailor->get_global_position();
	const float plate = LIFT_BOTTOM + (LIFT_TOP - LIFT_BOTTOM) * lift_;
	if (feet.x < SHAFT_LEFT - 8.0f || feet.x > SHAFT_RIGHT + 8.0f) {
		return false;
	}
	return p_beneath ? feet.y > plate + 2.0f : std::abs(feet.y - plate) < 4.0f && feet.x > SHAFT_LEFT + 4.0f && feet.x < SHAFT_RIGHT - 4.0f;
}

void TempleWaters::update_lift(float p_delta) {
	if (flooded_) {
		// Up with him on it, and down again for him if he steps off below.
		const PlayerController *sailor = player();
		const bool below = sailor != nullptr && sailor->get_global_position().y > HALL_FLOOR_FROM;
		const float goal = sailor_in_shaft(false) ? 1.0f : below ? 0.0f : lift_goal_;
		if (goal > lift_goal_) {
			print_verbose("dagon: the water lifts him");
			play("LiftSound");
		}
		lift_goal_ = goal;
	}
	if (!is_lift_moving()) {
		return;
	}
	// Never down onto him: it waits until he has stepped out from under it.
	if (lift_goal_ < lift_ && sailor_in_shaft(true)) {
		return;
	}
	const float step = (flooded_ ? FLOOD_LIFT_SPEED : LIFT_SPEED) * p_delta / (LIFT_BOTTOM - LIFT_TOP);
	lift_ = lift_goal_ > lift_ ? std::min(lift_ + step, lift_goal_) : std::max(lift_ - step, lift_goal_);
	place_lift();
}

void TempleWaters::place_lift() {
	if (Node2D *lift = part<Node2D>("Lift")) {
		lift->set_position(Vector2(lift->get_position().x, LIFT_BOTTOM + (LIFT_TOP - LIFT_BOTTOM) * lift_));
	}
}

void TempleWaters::restore_solved() {
	water_.restore_solved();
	door_ = 1.0f;
	show("Door/Drawn", false);
	set_solid("Door", false);
	lift_ = lift_goal_ = 0.0f;
	place_lift();
	show_water();
}

void TempleWaters::flood() {
	if (flooded_) {
		return;
	}
	flooded_ = true;
	lift_goal_ = lift_ = 0.0f;
	place_lift();
	// The weight goes under, and its door comes down: the hall is a dead end now, and the lift is the way.
	door_ = 1.0f;
	if (Node2D *door = part<Node2D>("Door/Drawn")) {
		door->set_position(Vector2(door->get_position().x, 0));
		door->set_visible(true);
	}
	set_solid("Door", true);
	show("Rising", true);
}

} // namespace dagon
