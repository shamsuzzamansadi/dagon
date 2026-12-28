#pragma once

// Plain-C++ rules for the broken mural: panels that turn a quarter at a time, and the lines that cross their edges. No
// Godot headers.

#include <array>
#include <cstddef>
#include <string>
#include <vector>

namespace dagon::core {

enum class Side {
	Top,
	Right,
	Bottom,
	Left,
};

// What reaches each side of a panel as it was first set, read clockwise: one letter a place, '.' for nothing.
using PanelEdges = std::array<std::string, 4>;

class Mural {
public:
	// The panels from left to right, how far each has been turned, and what must come in at the first one's left.
	void configure(std::vector<PanelEdges> p_panels, std::vector<int> p_turns, std::string p_source);

	// A quarter clockwise. False once the image is fixed.
	bool turn(std::size_t p_index);
	int turns(std::size_t p_index) const { return turns_[p_index]; }
	std::size_t size() const { return panels_.size(); }

	// The first seam the lines do not cross, from the left: 0 is the first panel's own left side. size() if they all do.
	std::size_t first_break() const;
	bool is_whole() const { return first_break() == size(); }

	void fix() { fixed_ = true; }
	bool is_fixed() const { return fixed_; }
	void restore_whole();

private:
	std::string edge(std::size_t p_index, Side p_side) const;

	std::vector<PanelEdges> panels_;
	std::vector<int> turns_;
	std::string source_;
	bool fixed_ = false;
};

} // namespace dagon::core
