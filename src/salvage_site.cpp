#include "salvage_site.hpp"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/line2d.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/print_string.hpp>
#include <godot_cpp/variant/packed_vector2_array.hpp>

#include <algorithm>
#include <cmath>

using namespace godot;

namespace dagon {

namespace {

constexpr float SPAR_LENGTH = 100.0f;
constexpr float SETTLE_SECONDS = 1.1f;
constexpr float HULL_SLIDE = 14.0f;
constexpr float NET_SECONDS = 0.7f;
// In the stage's own space, which is the world's.
const Vector2 SPAR_FOOT(389, -11);
const Vector2 BOW(147, -30);
const Vector2 TIMBER_TOP(262, -52);
const Vector2 FLUKE(322, -5);

// Where the brass has a wall to throw its pattern on: the cave's, and everything below the seabed.
constexpr float CAVE_LEFT = 648.0f;
constexpr float CAVE_RIGHT = 1010.0f;
constexpr float UNDERGROUND = 58.0f;
const Vector2 PATTERN_AHEAD(38, -34);
const Vector2 CAVE_CARVING(830, -34);

} // namespace

void SalvageSite::_bind_methods() {
	ClassDB::bind_method(D_METHOD("restore_done"), &SalvageSite::restore_done);
	ClassDB::bind_method(D_METHOD("is_across"), &SalvageSite::is_across);
	ClassDB::bind_method(D_METHOD("has_brass"), &SalvageSite::has_brass);
	ClassDB::bind_method(D_METHOD("get_spar"), &SalvageSite::get_spar);
	ClassDB::bind_method(D_METHOD("is_moving"), &SalvageSite::is_moving);
	ADD_SIGNAL(MethodInfo("spar_settled", PropertyInfo(Variant::INT, "spar")));
	ADD_SIGNAL(MethodInfo("brass_taken"));
}

SalvageSite::Pose SalvageSite::pose_of(core::Spar p_spar) {
	switch (p_spar) {
		case core::Spar::ThrownBack:
			return { -1.12f, Vector2(12, -15) };
		case core::Spar::FootHoisted:
			return { 2.25f, Vector2(-4, -36) };
		case core::Spar::Across:
			return { 1.66f, Vector2(0, 0) };
		case core::Spar::Standing:
			break;
	}
	return { -0.1f, Vector2(0, 0) };
}

void SalvageSite::_ready() {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	for (const char *name : { "LeadHigh", "LeadLow", "TieHead", "TieFoot", "Chock", "Brass" }) {
		listen(name, callable_mp(this, &SalvageSite::on_used));
	}
	if (brass_taken_) {
		return;
	}
	now_ = to_ = pose_of(core::Spar::Standing);
	set_solid("Bridge", false);
	refresh();
	draw_rig();
}

void SalvageSite::on_used(const StringName &p_id) {
	if (p_id == StringName("brass")) {
		take_brass(false);
		return;
	}
	bool changed = false;
	const core::Spar before = rig_.spar();
	if (p_id == StringName("chock")) {
		changed = rig_.is_released() ? rig_.ease() : rig_.release();
	} else if (p_id == StringName("lead_high") || p_id == StringName("lead_low")) {
		changed = rig_.lead(p_id == StringName("lead_high") ? core::Lead::High : core::Lead::Low);
	} else {
		changed = rig_.tie(p_id == StringName("tie_head") ? core::Tie::Head : core::Tie::Foot);
	}
	if (!changed) {
		return;
	}
	play("Creak");
	if (rig_.spar() != before) {
		settle(false);
	}
	refresh();
	draw_rig();
}

void SalvageSite::settle(bool p_instant) {
	from_ = now_;
	to_ = pose_of(rig_.spar());
	elapsed_ = 0.0f;
	moving_ = !p_instant;
	if (p_instant) {
		now_ = to_;
		hull_ = rig_.is_released() ? 1.0f : 0.0f;
	}
}

// Each fixed point offers only what would change something, and both choices at each are always one or the other: so a
// prompt says what can be done there, and never which is right.
void SalvageSite::refresh() {
	const bool open = !moving_ && !rig_.is_across();
	offer("LeadHigh", open && rig_.lead_now() != core::Lead::High);
	offer("LeadLow", open && rig_.lead_now() != core::Lead::Low);
	offer("TieHead", open && rig_.tie_now() != core::Tie::Head);
	offer("TieFoot", open && rig_.tie_now() != core::Tie::Foot);
	offer("Chock", open);
	if (Interactable *chock = part<Interactable>("Chock")) {
		chock->set_prompt(rig_.is_released() ? "Haul the hull back" : "Knock out the peg");
	}
	show("Peg", !rig_.is_released());
}

void SalvageSite::_physics_process(double p_delta) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	if (net_fall_ > 0.0f) {
		net_fall_ = std::max(net_fall_ - static_cast<float>(p_delta) / NET_SECONDS, 0.0f);
		if (Node2D *net = part<Node2D>("Net/Drawn")) {
			net->set_scale(Vector2(1, std::max(net_fall_, 0.12f)));
		}
	}
	throw_pattern(static_cast<float>(p_delta));
	if (!moving_) {
		return;
	}
	elapsed_ += static_cast<float>(p_delta);
	const float t = std::clamp(elapsed_ / SETTLE_SECONDS, 0.0f, 1.0f);
	// Slow to go, then down hard.
	const float eased = rig_.is_released() ? t * t : smooth_step(t);
	now_.angle = from_.angle + (to_.angle - from_.angle) * eased;
	now_.foot = from_.foot.lerp(to_.foot, eased);
	hull_ = rig_.is_released() ? eased : 1.0f - eased;
	if (t >= 1.0f) {
		moving_ = false;
		if (rig_.is_released()) {
			shake(0.4f);
			play("Fall");
		}
		switch (rig_.spar()) {
			case core::Spar::Across:
				set_solid("Bridge", true);
				answer("shore.spar_across");
				break;
			case core::Spar::ThrownBack:
				answer("shore.spar_back");
				break;
			case core::Spar::FootHoisted:
				answer("shore.spar_hoisted");
				break;
			case core::Spar::Standing:
				break;
		}
		print_verbose("dagon: spar=", static_cast<int>(rig_.spar()));
		emit_signal("spar_settled", static_cast<int>(rig_.spar()));
		refresh();
	}
	draw_rig();
}

void SalvageSite::draw_rig() {
	const Vector2 foot = SPAR_FOOT + now_.foot;
	if (Node2D *spar = part<Node2D>("Spar")) {
		spar->set_position(foot);
		spar->set_rotation(now_.angle);
	}
	const Vector2 slide(-HULL_SLIDE * hull_, 0.0f);
	if (Node2D *hull = part<Node2D>("Hull")) {
		hull->set_position(slide);
	}
	if (Line2D *line = part<Line2D>("Line")) {
		const bool to_head = rig_.tie_now() == core::Tie::Head;
		const Vector2 head = foot + Vector2(0, -SPAR_LENGTH + 4).rotated(now_.angle);
		const Vector2 low_end = foot + Vector2(0, -4).rotated(now_.angle);
		PackedVector2Array points;
		points.push_back(BOW + slide);
		points.push_back(rig_.lead_now() == core::Lead::High ? TIMBER_TOP : FLUKE);
		points.push_back(to_head ? head : low_end);
		line->set_points(points);
	}
}

// The net the fitting is laced into hangs across the way on, so nobody goes on without it.
void SalvageSite::take_brass(bool p_instant) {
	brass_taken_ = true;
	offer("Brass", false);
	show("Brass/Drawn", false);
	set_solid("Net", false);
	net_fall_ = p_instant ? 0.0f : 1.0f;
	if (p_instant) {
		if (Node2D *net = part<Node2D>("Net/Drawn")) {
			net->set_scale(Vector2(1, 0.12f));
		}
	} else {
		play("Creak");
		print_verbose("dagon: brass taken");
	}
	emit_signal("brass_taken");
}

void SalvageSite::throw_pattern(float p_delta) {
	const PlayerController *sailor = player();
	if (sailor == nullptr) {
		return;
	}
	const Vector2 feet = sailor->get_global_position();
	const CanvasItem *lantern = Object::cast_to<CanvasItem>(sailor->get_node_or_null(NodePath("Visual/Lantern")));
	const bool has_wall = feet.y > UNDERGROUND || (feet.x > CAVE_LEFT && feet.x < CAVE_RIGHT);
	const bool thrown = brass_taken_ && has_wall && (lantern == nullptr || lantern->is_visible());
	const Vector2 at = feet + Vector2(PATTERN_AHEAD.x * static_cast<float>(sailor->get_facing()), PATTERN_AHEAD.y);
	show("Pattern", thrown);
	if (Node2D *pattern = part<Node2D>("Pattern")) {
		pattern->set_global_position(at.round());
	}
	// The carving in the cave was cut to the same pattern, and takes the light when the two lie together.
	const bool together = thrown && std::abs(at.x - CAVE_CARVING.x) < 7.0f && feet.y <= 0.0f;
	carving_lit_ = std::clamp(carving_lit_ + (together ? p_delta * 2.5f : -p_delta * 0.6f), 0.0f, 1.0f);
	show("CaveEye", carving_lit_ > 0.0f, carving_lit_);
	if (carving_lit_ >= 1.0f && !carving_answered_) {
		carving_answered_ = true;
		print_verbose("dagon: the cave's carving takes the light");
		play("EyeSound");
	}
}

void SalvageSite::restore_done() {
	rig_.restore_across();
	settle(true);
	set_solid("Bridge", true);
	take_brass(true);
	refresh();
	draw_rig();
}

} // namespace dagon
