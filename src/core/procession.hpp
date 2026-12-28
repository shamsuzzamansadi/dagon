#pragma once

// Plain-C++ rules for the empty place in the procession, and the shadow that fills it. No Godot headers.
//
// He sets his light on one of the stands and steps in front of it. The light, he and the wall are in line, so his shadow
// is thrown from the light through him, and he moves and turns it by moving and turning himself.

#include <vector>

namespace dagon::core {

struct LightStand {
	float x = 0.0f;
	float y = 0.0f; // Of the flame.
	// Something else stands in this one's light, and its shadow lies over the empty place.
	bool obstructed = false;
};

struct ProcessionParams {
	float gap_x = 0.0f;
	float foot_y = 0.0f; // Where the carved figures' feet are.
	float throw_scale = 1.6f; // How much farther the wall is from the light than he is.
	float tolerance = 9.0f;
	float foot_tolerance = 10.0f;
	float left = 0.0f; // The carving's own ends. Beyond them his shadow falls on nothing.
	float right = 0.0f;
	// The way the one who stands faces: back at those who walk toward him, and not with them.
	int facing = -1;
	std::vector<LightStand> stands;
};

struct ThrownShadow {
	bool on_wall = false;
	float x = 0.0f;
	float foot_y = 0.0f;
	int facing = 1;
};

enum class Answer {
	Nothing, // No light set, or no shadow on the wall.
	Misplaced, // Across the others, or too high or low for the place.
	Obstructed, // In the place, with another shadow over it.
	WalksOn, // In the place, but facing as they do: he goes with them into the water, and it is empty again.
	Taken,
};

class Procession {
public:
	void configure(ProcessionParams p_params);

	// Sets the light on a stand, or takes it back with -1.
	bool set_light(int p_stand);
	int light() const { return light_; }

	ThrownShadow shadow(float p_feet_x, float p_feet_y, int p_facing) const;
	// What the wall answers if he stands still for it now. Taken is for good.
	Answer commit(float p_feet_x, float p_feet_y, int p_facing);
	bool is_taken() const { return taken_; }
	void restore_taken();
	// Wrong answers so far that had the shadow on the wall.
	int misses() const { return misses_; }

private:
	Answer judge(const ThrownShadow &p_shadow) const;

	ProcessionParams params_;
	int light_ = -1;
	bool taken_ = false;
	int misses_ = 0;
};

} // namespace dagon::core
