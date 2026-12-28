#pragma once

#include "core/counterpoise.hpp"
#include "stage.hpp"

namespace dagon {

// The great beam across the hollow, its two stones, and the way under the ribs that opens when its far end is borne down.
class SeabedBalance : public Stage {
	GDCLASS(SeabedBalance, Stage)

public:
	void _ready() override;
	void _physics_process(double p_delta) override;

	void restore_open();
	// The returning sea comes up under it: the stones go, it floats level, and it is a bridge again.
	void flood();
	bool is_open() const { return rule_.is_open(); }
	bool is_moving() const { return settle_ < 1.0f; }
	// -1 with its left end down, 0 level, +1 with its right end down.
	int get_tilt() const;
	int get_near_stone() const { return static_cast<int>(rule_.near_stone()); }
	int get_far_stone() const { return static_cast<int>(rule_.far_stone()); }

protected:
	static void _bind_methods();

private:
	void on_used(const godot::StringName &p_id);
	void begin();
	float goal_angle() const;
	godot::Vector2 near_goal() const;
	godot::Vector2 far_goal() const;
	godot::Vector2 on_beam(float p_along) const;
	int side_of(const char *p_stone) const;
	void refresh();
	void place();
	void raise_door(float p_part);

	core::Counterpoise rule_;
	bool flooded_ = false;
	bool was_open_ = false;
	float angle_ = 0.0f;
	float angle_from_ = 0.0f;
	godot::Vector2 near_from_;
	godot::Vector2 far_from_;
	godot::Vector2 near_at_;
	godot::Vector2 far_at_;
	float settle_ = 1.0f;
	bool falling_ = false;
	float door_ = 0.0f;
};

} // namespace dagon
