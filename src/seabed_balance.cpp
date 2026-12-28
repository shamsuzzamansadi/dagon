#include "seabed_balance.hpp"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/print_string.hpp>

#include <algorithm>
#include <cmath>

using namespace godot;

namespace dagon {

namespace {

// The stage's own space is the world's.
const Vector2 PIVOT(2214, 4);
constexpr float TILT = 0.53f;
constexpr float SUNK_TILT = 0.58f;
constexpr float NEAR_PLACES[] = { -44.0f, -12.0f, 22.0f };
constexpr float FAR_PLACE = 48.0f;
constexpr float STONE_ABOVE = 12.0f;
const Vector2 NEAR_LEDGE(2133, -66);
const Vector2 FAR_LEDGE(2304, -58);
const Vector2 FAR_BANK(2312, -8);
constexpr float MOVE_SECONDS = 1.1f;
// Of that time, how much a stone takes to fall or roll before the beam answers it.
constexpr float STONE_PART = 0.4f;
constexpr float DOOR_SECONDS = 1.6f;
constexpr float DOOR_RISE = 34.0f;
constexpr float SILL_SINKS = 5.0f;

} // namespace

void SeabedBalance::_bind_methods() {
	ClassDB::bind_method(D_METHOD("restore_open"), &SeabedBalance::restore_open);
	ClassDB::bind_method(D_METHOD("flood"), &SeabedBalance::flood);
	ClassDB::bind_method(D_METHOD("is_open"), &SeabedBalance::is_open);
	ClassDB::bind_method(D_METHOD("is_moving"), &SeabedBalance::is_moving);
	ClassDB::bind_method(D_METHOD("get_tilt"), &SeabedBalance::get_tilt);
	ClassDB::bind_method(D_METHOD("get_near_stone"), &SeabedBalance::get_near_stone);
	ClassDB::bind_method(D_METHOD("get_far_stone"), &SeabedBalance::get_far_stone);
	ADD_SIGNAL(MethodInfo("opened"));
}

int SeabedBalance::get_tilt() const {
	if (flooded_) {
		return 0;
	}
	return static_cast<int>(rule_.tilt()) - static_cast<int>(core::Tilt::Level);
}

float SeabedBalance::goal_angle() const {
	return static_cast<float>(get_tilt()) * (rule_.is_open() && get_tilt() > 0 ? SUNK_TILT : TILT);
}

Vector2 SeabedBalance::on_beam(float p_along) const {
	return PIVOT + Vector2(p_along, -STONE_ABOVE).rotated(angle_);
}

Vector2 SeabedBalance::near_goal() const {
	if (rule_.near_stone() == core::NearStone::Ledge) {
		return NEAR_LEDGE;
	}
	return on_beam(NEAR_PLACES[static_cast<int>(rule_.near_stone()) - 1]);
}

Vector2 SeabedBalance::far_goal() const {
	switch (rule_.far_stone()) {
		case core::FarStone::Beam:
			return on_beam(FAR_PLACE);
		case core::FarStone::Bank:
			return FAR_BANK;
		case core::FarStone::Ledge:
			break;
	}
	return FAR_LEDGE;
}

void SeabedBalance::_ready() {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	listen("NearStone/Push", callable_mp(this, &SeabedBalance::on_used));
	listen("FarStone/Push", callable_mp(this, &SeabedBalance::on_used));
	angle_ = goal_angle();
	place();
	refresh();
}

// He pushes away from himself, so where he stands is which way it goes.
int SeabedBalance::side_of(const char *p_stone) const {
	const PlayerController *sailor = player();
	const Node2D *stone = part<Node2D>(p_stone);
	if (sailor == nullptr || stone == nullptr) {
		return 1;
	}
	return sailor->get_global_position().x <= stone->get_global_position().x ? 1 : -1;
}

void SeabedBalance::on_used(const StringName &p_id) {
	if (is_moving() || flooded_) {
		return;
	}
	const bool near_one = p_id == StringName("near_stone");
	const int way = side_of(near_one ? "NearStone" : "FarStone");
	falling_ = near_one ? rule_.near_stone() == core::NearStone::Ledge : rule_.far_stone() == core::FarStone::Ledge;
	const int tilt_before = get_tilt();
	const bool moved = near_one ? (falling_ ? way > 0 && rule_.drop_near() : rule_.push_near(way)) : (falling_ ? way < 0 && rule_.drop_far() : rule_.push_far(way));
	if (!moved) {
		return;
	}
	print_verbose("dagon: beam near=", get_near_stone(), " far=", get_far_stone(), " tilt=", get_tilt(), " open=", rule_.is_open());
	begin();
	play("Sound");
	if (rule_.is_open() && !was_open_) {
		answer("abyss.sill_opens");
	} else if (get_tilt() > 0 && rule_.near_stone() == core::NearStone::BeamRight) {
		answer("abyss.sill_gives");
	} else if (falling_ && !near_one && tilt_before < 0 && get_tilt() == 0) {
		say("abyss.crossing");
	} else if (get_tilt() != tilt_before && falling_) {
		answer("abyss.beam_falls");
	}
}

void SeabedBalance::begin() {
	settle_ = 0.0f;
	angle_from_ = angle_;
	near_from_ = near_at_;
	far_from_ = far_at_;
	refresh();
}

void SeabedBalance::_physics_process(double p_delta) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	const float delta = static_cast<float>(p_delta);
	if (is_moving()) {
		settle_ = std::min(settle_ + delta / MOVE_SECONDS, 1.0f);
		const float swing = std::clamp((settle_ - STONE_PART) / (1.0f - STONE_PART), 0.0f, 1.0f);
		angle_ = angle_from_ + (goal_angle() - angle_from_) * smooth_step(swing);
		if (!is_moving()) {
			shake(get_tilt() == 0 ? 0.25f : 0.4f);
			if (rule_.is_open() && !was_open_) {
				was_open_ = true;
				play("DoorSound");
				print_verbose("dagon: the way under the ribs is open");
				emit_signal("opened");
			}
		}
		place();
	}
	if (was_open_ && door_ < 1.0f) {
		raise_door(std::min(door_ + delta / DOOR_SECONDS, 1.0f));
	}
	refresh();
}

void SeabedBalance::place() {
	if (Node2D *beam = part<Node2D>("Beam")) {
		beam->set_rotation(angle_);
	}
	const float roll = std::clamp(settle_ / STONE_PART, 0.0f, 1.0f);
	const auto travel = [&](const Vector2 &p_from, const Vector2 &p_to) {
		// Falling it drops faster and faster; rolling along the beam it goes with the beam.
		return Vector2(p_from.x + (p_to.x - p_from.x) * roll, p_from.y + (p_to.y - p_from.y) * (falling_ ? roll * roll : roll));
	};
	near_at_ = travel(near_from_, near_goal());
	far_at_ = travel(far_from_, far_goal());
	if (!is_moving() || roll >= 1.0f) {
		near_at_ = near_goal();
		far_at_ = far_goal();
	}
	if (Node2D *stone = part<Node2D>("NearStone")) {
		stone->set_position(near_at_);
	}
	if (Node2D *stone = part<Node2D>("FarStone")) {
		stone->set_position(far_at_);
	}
	if (Node2D *sill = part<Node2D>("Sill")) {
		sill->set_position(Vector2(sill->get_position().x, rule_.is_open() && !flooded_ ? SILL_SINKS * std::clamp((settle_ - 0.8f) / 0.2f, 0.0f, 1.0f) : 0.0f));
	}
}

void SeabedBalance::raise_door(float p_part) {
	door_ = p_part;
	if (Node2D *drawn = part<Node2D>("Door/Drawn")) {
		drawn->set_position(Vector2(drawn->get_position().x, -DOOR_RISE * p_part));
		drawn->set_visible(p_part < 1.0f);
	}
	if (p_part >= 1.0f) {
		set_solid("Door", false);
	}
}

void SeabedBalance::refresh() {
	const bool ready = !is_moving() && !flooded_;
	const auto offer_push = [&](const char *p_stone, const char *p_push, bool p_on_ledge, int p_off_ledge, bool p_can) {
		const int way = side_of(p_stone);
		Interactable *push = part<Interactable>(p_push);
		if (push == nullptr) {
			return;
		}
		push->set_enabled(ready && (p_on_ledge ? way == p_off_ledge : p_can));
		push->set_prompt(p_on_ledge ? "Push the stone off" : way > 0 ? "Push the stone right" : "Push the stone left");
	};
	offer_push("NearStone", "NearStone/Push", rule_.near_stone() == core::NearStone::Ledge, 1, rule_.can_push_near(side_of("NearStone")));
	offer_push("FarStone", "FarStone/Push", rule_.far_stone() == core::FarStone::Ledge, -1, rule_.can_push_far(side_of("FarStone")));
}

void SeabedBalance::restore_open() {
	rule_.restore_open();
	was_open_ = true;
	settle_ = 1.0f;
	angle_ = goal_angle();
	place();
	raise_door(1.0f);
	refresh();
}

void SeabedBalance::flood() {
	if (flooded_) {
		return;
	}
	flooded_ = true;
	falling_ = false;
	begin();
	show("NearStone", false);
	show("FarStone", false);
	show("Rising", true);
}

} // namespace dagon
