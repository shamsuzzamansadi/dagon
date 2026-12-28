#include "mural_panels.hpp"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/print_string.hpp>

#include <algorithm>
#include <cmath>

using namespace godot;

namespace dagon {

namespace {

constexpr int PANELS = 3;
constexpr float QUARTER = 1.57079633f;
constexpr float RUN_SECONDS = 2.0f;
constexpr float SEAM_SECONDS = 0.35f;
constexpr int MISSES_BEFORE_HINT = 3;

} // namespace

void MuralPanels::_bind_methods() {
	ClassDB::bind_method(D_METHOD("press", "id"), &MuralPanels::press);
	ClassDB::bind_method(D_METHOD("restore_whole"), &MuralPanels::restore_whole);
	ClassDB::bind_method(D_METHOD("is_whole"), &MuralPanels::is_whole);
	ClassDB::bind_method(D_METHOD("is_fixed"), &MuralPanels::is_fixed);
	ClassDB::bind_method(D_METHOD("get_first_break"), &MuralPanels::get_first_break);
	ClassDB::bind_method(D_METHOD("get_turns", "panel"), &MuralPanels::get_turns);
	ClassDB::bind_method(D_METHOD("is_running"), &MuralPanels::is_running);
	ADD_SIGNAL(MethodInfo("passed", PropertyInfo(Variant::STRING_NAME, "id")));
	ADD_SIGNAL(MethodInfo("broken", PropertyInfo(Variant::INT, "seam")));
	ADD_SIGNAL(MethodInfo("made_whole"));
}

void MuralPanels::_ready() {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	// w the water, s the line of sight. The middle panel is right only with its figure upside down, as things are in
	// water, so that setting each one upright is a fair mistake and joining the lines is the answer.
	rule_.configure({ { "...", "s.w", "...", "w.." }, { "...", "s.w", "...", "w.s" }, { "...", "...", "...", "w.s" } }, { 2, 1, 3 }, "..w");
	for (const char *name : { "Panel0", "Panel1", "Panel2" }) {
		listen(name, callable_mp(this, &MuralPanels::on_used));
	}
	for (int i = 0; i < PANELS; i++) {
		angles_[i] = static_cast<float>(get_turns(i)) * QUARTER;
	}
	show_panels();
}

void MuralPanels::on_used(const StringName &p_id) {
	const int index = static_cast<int>(String(p_id).right(1).to_int());
	if (is_running() || !rule_.turn(static_cast<std::size_t>(index))) {
		return;
	}
	angles_[index] = static_cast<float>(get_turns(index)) * QUARTER - QUARTER;
	play("TurnSound");
	print_verbose("dagon: panel=", index, " turns=", get_turns(index));
	show_panels();
}

void MuralPanels::press(const StringName &p_id) {
	if (is_running()) {
		return;
	}
	if (rule_.is_whole()) {
		if (!rule_.is_fixed()) {
			rule_.fix();
			print_verbose("dagon: the mural is whole");
			show_panels();
			emit_signal("made_whole");
		}
		emit_signal("passed", p_id);
		return;
	}
	broken_at_ = get_first_break();
	misses_++;
	run_ = RUN_SECONDS;
	print_verbose("dagon: the mural breaks at ", broken_at_);
	answer(broken_at_ == 0 ? "mural.breaks_at_the_water" : broken_at_ == 1 ? "mural.breaks_at_the_figures" : "mural.breaks_at_the_eye");
	play("BreakSound");
	emit_signal("broken", broken_at_);
}

void MuralPanels::_physics_process(double p_delta) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	const float delta = static_cast<float>(p_delta);
	run_ = std::max(run_ - delta, 0.0f);
	for (int i = 0; i < PANELS; i++) {
		const float goal = static_cast<float>(get_turns(i)) * QUARTER;
		angles_[i] = std::min(angles_[i] + delta * QUARTER / 0.3f, goal);
	}
	show_panels();
}

void MuralPanels::show_panels() {
	const float since = RUN_SECONDS - run_;
	for (int i = 0; i < PANELS; i++) {
		const String name = String("Panel") + String::num_int64(i);
		if (Node2D *drawn = Object::cast_to<Node2D>(get_node_or_null(name + String("/Drawn")))) {
			drawn->set_rotation(angles_[i]);
		}
		// The light gets as far as the lines do, and stops where they do.
		if (CanvasItem *lit = Object::cast_to<CanvasItem>(get_node_or_null(name + String("/Drawn/Lit")))) {
			lit->set_visible(rule_.is_fixed() || (is_running() && i < broken_at_ && since >= static_cast<float>(i) * SEAM_SECONDS));
		}
		if (Interactable *panel = Object::cast_to<Interactable>(get_node_or_null(name))) {
			panel->set_enabled(!rule_.is_fixed() && !is_running());
		}
		const String spill = String("Spill") + String::num_int64(i);
		show(spill.utf8().get_data(), !rule_.is_fixed() && i == broken_at_ && ((is_running() && since >= static_cast<float>(i) * SEAM_SECONDS) || misses_ >= MISSES_BEFORE_HINT), is_running() ? 1.0f : 0.45f);
	}
}

void MuralPanels::restore_whole() {
	rule_.restore_whole();
	for (float &angle : angles_) {
		angle = 0.0f;
	}
	run_ = 0.0f;
	show_panels();
}

} // namespace dagon
