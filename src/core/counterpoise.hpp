#pragma once

// Plain-C++ rules for the great beam across the hollow: two stones, where they lie, and which end that brings down. No
// Godot headers.

namespace dagon::core {

enum class Tilt {
	LeftDown, // Its right end is up at the high ledge.
	Level, // It meets the bank on the far side.
	RightDown, // Its right end is on the sill.
};

// Where the stone from the near ledges is. The three places on the beam run left to right.
enum class NearStone {
	Ledge,
	BeamLeft,
	BeamMiddle,
	BeamRight,
};

// Where the stone from the high ledge is. It only ever lies at the beam's right end.
enum class FarStone {
	Ledge,
	Beam,
	Bank,
};

class Counterpoise {
public:
	// Over the edge of its ledge and down onto the beam. Once each.
	bool drop_near();
	bool drop_far();
	// One place along, -1 left or +1 right. False, with nothing changed, if it will not go that way.
	bool push_near(int p_direction);
	bool push_far(int p_direction);
	bool can_push_near(int p_direction) const;
	bool can_push_far(int p_direction) const;

	// Above 0 the right end is the heavier.
	int moment() const;
	Tilt tilt() const;
	// Both stones at the right end sink the sill, and the way under the ribs opens for good. One is not enough.
	bool is_open() const { return open_; }
	void restore_open();

	NearStone near_stone() const { return near_; }
	FarStone far_stone() const { return far_; }

private:
	void settle();

	NearStone near_ = NearStone::Ledge;
	FarStone far_ = FarStone::Ledge;
	bool open_ = false;
};

} // namespace dagon::core
