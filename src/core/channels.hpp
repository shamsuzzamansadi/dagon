#pragma once

// Plain-C++ rules for the temple's water: three stones that turn it, and four places it can end. No Godot headers.

#include <array>
#include <cstddef>

namespace dagon::core {

inline constexpr std::size_t DIVERTERS = 3;

enum class Outlet {
	Drowned, // The basin it has always run into, and what lies on its floor.
	Crack, // Away into the rock.
	Bowl, // The offering bowl, and its lid.
	Float, // The well with the counterweight in it.
};

inline constexpr std::size_t OUTLETS = 4;

struct ChannelParams {
	double fill_seconds = 2.4;
	double drain_seconds = 3.0;
};

class Channels {
public:
	void configure(const ChannelParams &p_params) { params_ = p_params; }

	// Turns one stone to its next face. False once the counterweight is up: nothing is left to turn it back.
	bool turn(std::size_t p_index);
	int face(std::size_t p_index) const { return p_index < DIVERTERS ? faces_[p_index] : 0; }

	Outlet outlet() const;
	// How many of the stones the water passes on its way, from the first.
	std::size_t stones_passed() const;

	// Fills where the water runs and drains the rest. True on the call that lifts the counterweight.
	bool update(double p_delta);
	double level(Outlet p_outlet) const { return levels_[static_cast<std::size_t>(p_outlet)]; }

	bool is_solved() const { return solved_; }
	void restore_solved();

private:
	ChannelParams params_;
	std::array<int, DIVERTERS> faces_{};
	std::array<double, OUTLETS> levels_{ 1.0, 0.0, 0.0, 0.0 };
	bool solved_ = false;
};

} // namespace dagon::core
