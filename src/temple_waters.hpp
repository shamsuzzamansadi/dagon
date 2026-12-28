#pragma once

#include "core/channels.hpp"
#include "stage.hpp"

namespace dagon {

// The hall under the ribs: the water and the stones that turn it, the counterweight it lifts, the inner gallery's door,
// and the lift between the gallery and the seabed.
class TempleWaters : public Stage {
	GDCLASS(TempleWaters, Stage)

public:
	void _ready() override;
	void _physics_process(double p_delta) override;

	void restore_solved();
	// The returning sea fills the shaft from below, and carries the lift up under anyone who steps on it.
	void flood();
	bool is_solved() const { return water_.is_solved(); }
	int get_outlet() const { return static_cast<int>(water_.outlet()); }
	int get_face(int p_index) const { return water_.face(static_cast<std::size_t>(p_index)); }
	double get_level(int p_outlet) const;
	// 0 at the gallery, 1 at the seabed.
	float get_lift() const { return lift_; }
	bool is_lift_moving() const { return lift_ != lift_goal_; }

protected:
	static void _bind_methods();

private:
	void on_used(const godot::StringName &p_id);
	void show_water();
	void place_lift();
	void update_lift(float p_delta);
	bool sailor_in_shaft(bool p_beneath) const;

	core::Channels water_;
	float running_ = 10.0f; // Since the water last changed its way.
	float door_ = 0.0f;
	float lift_ = 1.0f;
	float lift_goal_ = 1.0f;
	bool lid_off_ = false;
	bool flooded_ = false;
	float gloom_ = 0.0f;
};

} // namespace dagon
