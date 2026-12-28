#include "procession_rite.hpp"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/sprite2d.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/print_string.hpp>

#include <algorithm>
#include <cmath>
#include <utility>

using namespace godot;

namespace dagon {

namespace {

constexpr float GAP_X = 2854.0f;
constexpr float WALL_LEFT = 2706.0f;
constexpr float WALL_RIGHT = 2934.0f;
constexpr float WALL_FOOT = -4.0f;
constexpr int STANDS = 3;
constexpr int WALKERS = 4;
constexpr float ANSWER_SECONDS = 1.8f;
constexpr float SEAL_SECONDS = 1.4f;
constexpr float SEAL_DEPTH = 88.0f;
constexpr float BOW_SECONDS = 1.6f;
// He set his light down and went off without it: past here he has it again.
constexpr float LEAVES_LEFT = 2640.0f;
constexpr float LEAVES_RIGHT = 3040.0f;
constexpr int MISSES_BEFORE_HINT = 3;

} // namespace

void ProcessionRite::_bind_methods() {
	ClassDB::bind_method(D_METHOD("restore_taken"), &ProcessionRite::restore_taken);
	ClassDB::bind_method(D_METHOD("is_taken"), &ProcessionRite::is_taken);
	ClassDB::bind_method(D_METHOD("get_light"), &ProcessionRite::get_light);
	ClassDB::bind_method(D_METHOD("get_misses"), &ProcessionRite::get_misses);
	ClassDB::bind_method(D_METHOD("is_answering"), &ProcessionRite::is_answering);
	ClassDB::bind_method(D_METHOD("is_seal_down"), &ProcessionRite::is_seal_down);
	ADD_SIGNAL(MethodInfo("answered", PropertyInfo(Variant::INT, "answer")));
}

void ProcessionRite::_ready() {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	core::ProcessionParams params;
	params.gap_x = GAP_X;
	params.left = WALL_LEFT;
	params.right = WALL_RIGHT;
	for (int i = 0; i < STANDS; i++) {
		const String name = String("Stand") + String::num_int64(i);
		core::LightStand stand;
		if (const Node2D *node = Object::cast_to<Node2D>(get_node_or_null(name))) {
			stand.x = static_cast<float>(node->get_position().x);
			// Its foot, so that someone at its own level throws a shadow with its feet at that level.
			stand.y = static_cast<float>(node->get_position().y) + 14.0f;
		}
		stand.obstructed = i == 1;
		params.stands.push_back(stand);
		stand_x_.push_back(stand.x);
		listen(name.utf8().get_data(), callable_mp(this, &ProcessionRite::on_used));
	}
	rule_.configure(std::move(params));
	listen("Commit", callable_mp(this, &ProcessionRite::on_used));
	show_shadow();
	show_figures();
}

void ProcessionRite::on_used(const StringName &p_id) {
	if (is_answering() || rule_.is_taken()) {
		return;
	}
	if (p_id == StringName("commit")) {
		stand_still();
		return;
	}
	const int stand = static_cast<int>(String(p_id).right(1).to_int());
	if (rule_.set_light(rule_.light() == stand ? -1 : stand)) {
		print_verbose("dagon: light=", rule_.light());
		play("SetSound");
		show_shadow();
	}
}

void ProcessionRite::stand_still() {
	const PlayerController *sailor = player();
	if (sailor == nullptr) {
		return;
	}
	const Vector2 feet = sailor->get_global_position();
	held_ = rule_.shadow(static_cast<float>(feet.x), static_cast<float>(feet.y), sailor->get_facing());
	answer_ = rule_.commit(static_cast<float>(feet.x), static_cast<float>(feet.y), sailor->get_facing());
	if (answer_ == core::Answer::Nothing) {
		return;
	}
	print_verbose("dagon: the wall answers ", static_cast<int>(answer_));
	emit_signal("answered", static_cast<int>(answer_));
	answering_ = ANSWER_SECONDS;
	switch (answer_) {
		case core::Answer::Misplaced:
			play("NoSound");
			answer("abyss.shadow_misplaced");
			break;
		case core::Answer::Obstructed:
			play("NoSound");
			answer("abyss.shadow_obstructed");
			break;
		case core::Answer::WalksOn:
			play("NoSound");
			answer("abyss.shadow_walks_on");
			break;
		case core::Answer::Taken:
			answering_ = 0.0f;
			carry_light(true);
			answer("abyss.place_taken");
			play("SealSound");
			shake(0.35f);
			if (Interactable *relief = part<Interactable>("Relief")) {
				relief->use_line("abyss.relief_after");
			}
			offer("SealStone", false);
			break;
		case core::Answer::Nothing:
			break;
	}
}

// One light: it is with him, or on a stand.
void ProcessionRite::carry_light(bool p_carried) const {
	if (const PlayerController *sailor = player()) {
		if (CanvasItem *lantern = Object::cast_to<CanvasItem>(sailor->get_node_or_null(NodePath("Visual/Lantern")))) {
			lantern->set_visible(p_carried);
		}
	}
}

void ProcessionRite::_physics_process(double p_delta) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	const float delta = static_cast<float>(p_delta);
	answering_ = std::max(answering_ - delta, 0.0f);
	if (rule_.is_taken()) {
		if (bowing_ < 1.0f || seal_ < 1.0f) {
			bowing_ = std::min(bowing_ + delta / BOW_SECONDS, 1.0f);
			seal_ = std::min(seal_ + delta / SEAL_SECONDS, 1.0f);
			show_seal();
		}
	} else if (const PlayerController *sailor = player(); sailor != nullptr && rule_.light() >= 0) {
		const float x = static_cast<float>(sailor->get_global_position().x);
		if (x < LEAVES_LEFT || x > LEAVES_RIGHT) {
			rule_.set_light(-1);
		}
	}
	show_shadow();
	show_figures();
}

void ProcessionRite::show_shadow() {
	const PlayerController *sailor = player();
	const bool lit = rule_.light() >= 0;
	core::ThrownShadow thrown = held_;
	if (sailor != nullptr && !is_answering()) {
		const Vector2 feet = sailor->get_global_position();
		thrown = rule_.shadow(static_cast<float>(feet.x), static_cast<float>(feet.y), sailor->get_facing());
	}
	const float gone = is_answering() ? 1.0f - answering_ / ANSWER_SECONDS : 0.0f;
	if (Sprite2D *shadow = part<Sprite2D>("Clip/Shadow")) {
		float x = thrown.x;
		float alpha = 0.92f;
		if (is_answering() && answer_ == core::Answer::WalksOn) {
			// He goes on with them, down into the water, and leaves the place as it was.
			x += (WALL_RIGHT + 14.0f - thrown.x) * gone;
		} else if (is_answering()) {
			alpha *= std::fmod(gone * 9.0f, 2.0f) < 1.0f ? 1.0f - gone : 0.15f;
		}
		shadow->set_visible(lit && thrown.on_wall);
		shadow->set_position(Vector2(std::round(x), std::round(thrown.foot_y + WALL_FOOT)));
		shadow->set_flip_h(thrown.facing < 0);
		shadow->set_modulate(Color(1, 1, 1, alpha));
	}
	show("Clip/Pillar", rule_.light() == 1);
	for (int i = 0; i < STANDS; i++) {
		const String name = String("Stand") + String::num_int64(i);
		const bool here = rule_.light() == i;
		if (Interactable *stand = Object::cast_to<Interactable>(get_node_or_null(name))) {
			stand->set_enabled(!rule_.is_taken() && !is_answering());
			stand->set_prompt(here ? "Take back the light" : "Set the light and the brass here");
		}
		if (CanvasItem *lamp = Object::cast_to<CanvasItem>(get_node_or_null(name + String("/Lamp")))) {
			lamp->set_visible(here);
		}
	}
	if (!rule_.is_taken()) {
		carry_light(!lit);
	}
	// The one thing to do here is the same wherever the shadow falls. What it does is the wall's to say.
	if (Interactable *commit = part<Interactable>("Commit")) {
		commit->set_enabled(lit && thrown.on_wall && !is_answering() && !rule_.is_taken());
		if (sailor != nullptr) {
			commit->set_global_position(sailor->get_global_position() + Vector2(0, -36));
		}
	}
	show("Hint", !rule_.is_taken() && rule_.misses() >= MISSES_BEFORE_HINT, 0.85f);
}

// They walk until the place is filled. Then they go down on their knees, to him.
void ProcessionRite::show_figures() {
	const PlayerController *sailor = player();
	for (int i = 0; i < WALKERS; i++) {
		if (Sprite2D *figure = Object::cast_to<Sprite2D>(get_node_or_null(String("Walker") + String::num_int64(i)))) {
			const bool down = rule_.is_taken() && bowing_ * static_cast<float>(WALKERS) >= static_cast<float>(WALKERS - 1 - i) + 0.4f;
			figure->set_frame(down ? 2 : i % 2);
			figure->set_flip_h(down && sailor != nullptr && sailor->get_global_position().x < figure->get_global_position().x);
		}
	}
	show("Cut", rule_.is_taken());
}

void ProcessionRite::show_seal() {
	if (Node2D *drawn = part<Node2D>("Seal/Drawn")) {
		drawn->set_position(Vector2(drawn->get_position().x, SEAL_DEPTH * seal_ * seal_ - SEAL_DEPTH));
		drawn->set_visible(seal_ < 1.0f);
	}
	if (seal_ >= 1.0f) {
		set_solid("Seal", false);
		print_verbose("dagon: passage open");
	}
}

void ProcessionRite::restore_taken() {
	rule_.restore_taken();
	bowing_ = 1.0f;
	seal_ = 1.0f;
	show_seal();
	offer("SealStone", false);
	if (Interactable *relief = part<Interactable>("Relief")) {
		relief->use_line("abyss.relief_after");
	}
	show_shadow();
	show_figures();
}

} // namespace dagon
