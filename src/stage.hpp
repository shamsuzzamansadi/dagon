#pragma once

#include "camera_rig.hpp"
#include "hud.hpp"
#include "interactable.hpp"
#include "player_controller.hpp"

#include <godot_cpp/classes/node2d.hpp>
#include <godot_cpp/variant/node_path.hpp>
#include <godot_cpp/variant/string_name.hpp>
#include <godot_cpp/variant/vector2.hpp>

namespace dagon {

// One problem on the way, in a scene of its own: its rules are in core/, and this moves what stands for them. A stage
// finds its parts by name among its own children and looks them up each time, so a part that is missing is only not
// shown, and never stops the game. It asks nothing of the story: GameDirector restores it, and hears when it is done.
class Stage : public godot::Node2D {
	GDCLASS(Stage, godot::Node2D)

public:
	void set_player_path(const godot::NodePath &p_value) { player_path_ = p_value; }
	godot::NodePath get_player_path() const { return player_path_; }
	void set_hud_path(const godot::NodePath &p_value) { hud_path_ = p_value; }
	godot::NodePath get_hud_path() const { return hud_path_; }
	void set_camera_path(const godot::NodePath &p_value) { camera_path_ = p_value; }
	godot::NodePath get_camera_path() const { return camera_path_; }

protected:
	static void _bind_methods();

	template <typename T>
	T *part(const char *p_name) const {
		return godot::Object::cast_to<T>(get_node_or_null(godot::NodePath(p_name)));
	}

	PlayerController *player() const;
	// Its answer to a press, in words. Not a line, so it never uses up the next press.
	void answer(const char *p_line) const;
	// A line he says, which has its place and its voice.
	void say(const char *p_line) const;
	void shake(float p_amount) const;
	void play(const char *p_sound) const;
	// Sends every press on this Interactable to p_handler, which is told its interaction_id.
	void listen(const char *p_interactable, const godot::Callable &p_handler) const;
	void offer(const char *p_interactable, bool p_enabled) const;
	void show(const char *p_name, bool p_visible, float p_alpha = 1.0f) const;
	// Takes a body out of the way or puts it back. Deferred, as a press can come from inside a physics callback.
	void set_solid(const char *p_body, bool p_solid) const;

private:
	godot::NodePath player_path_;
	godot::NodePath hud_path_;
	godot::NodePath camera_path_;
};

// 0 to 1 and slow at both ends.
float smooth_step(float p_t);

} // namespace dagon
