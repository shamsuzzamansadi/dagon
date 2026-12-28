#include "stage.hpp"

#include "narration.hpp"

#include <godot_cpp/classes/audio_stream_player2d.hpp>
#include <godot_cpp/classes/canvas_item.hpp>
#include <godot_cpp/classes/collision_object2d.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/error_macros.hpp>

#include <algorithm>

using namespace godot;

namespace dagon {

float smooth_step(float p_t) {
	const float t = std::clamp(p_t, 0.0f, 1.0f);
	return t * t * (3.0f - 2.0f * t);
}

void Stage::_bind_methods() {
#define DAGON_BIND_PATH(m_name, m_type)                                           \
	ClassDB::bind_method(D_METHOD("set_" #m_name, "path"), &Stage::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &Stage::get_##m_name);         \
	ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, #m_name, PROPERTY_HINT_NODE_PATH_VALID_TYPES, m_type), "set_" #m_name, "get_" #m_name)

	DAGON_BIND_PATH(player_path, "PlayerController");
	DAGON_BIND_PATH(hud_path, "Hud");
	DAGON_BIND_PATH(camera_path, "CameraRig");

#undef DAGON_BIND_PATH
}

PlayerController *Stage::player() const {
	return player_path_.is_empty() ? nullptr : Object::cast_to<PlayerController>(get_node_or_null(player_path_));
}

void Stage::answer(const char *p_line) const {
	if (Hud *hud = hud_path_.is_empty() ? nullptr : Object::cast_to<Hud>(get_node_or_null(hud_path_))) {
		hud->show_caption(narration::line_text(p_line));
	}
}

void Stage::say(const char *p_line) const {
	if (Hud *hud = hud_path_.is_empty() ? nullptr : Object::cast_to<Hud>(get_node_or_null(hud_path_))) {
		hud->say(p_line);
	}
}

void Stage::shake(float p_amount) const {
	if (CameraRig *camera = camera_path_.is_empty() ? nullptr : Object::cast_to<CameraRig>(get_node_or_null(camera_path_))) {
		camera->add_trauma(p_amount);
	}
}

void Stage::play(const char *p_sound) const {
	if (AudioStreamPlayer2D *sound = part<AudioStreamPlayer2D>(p_sound)) {
		sound->play();
	}
}

void Stage::listen(const char *p_interactable, const Callable &p_handler) const {
	if (Interactable *interactable = part<Interactable>(p_interactable)) {
		interactable->connect("interacted", p_handler);
	} else {
		ERR_PRINT(String(get_name()) + ": there is no Interactable named " + p_interactable + ".");
	}
}

void Stage::offer(const char *p_interactable, bool p_enabled) const {
	if (Interactable *interactable = part<Interactable>(p_interactable)) {
		interactable->set_enabled(p_enabled);
	}
}

void Stage::show(const char *p_name, bool p_visible, float p_alpha) const {
	if (CanvasItem *item = part<CanvasItem>(p_name)) {
		item->set_visible(p_visible);
		item->set_modulate(Color(1, 1, 1, p_alpha));
	}
}

void Stage::set_solid(const char *p_body, bool p_solid) const {
	if (CollisionObject2D *body = part<CollisionObject2D>(p_body)) {
		body->set_deferred("collision_layer", p_solid ? 1 : 0);
	}
}

} // namespace dagon
