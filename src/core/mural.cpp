#include "core/mural.hpp"

#include <algorithm>
#include <utility>

namespace dagon::core {

void Mural::configure(std::vector<PanelEdges> p_panels, std::vector<int> p_turns, std::string p_source) {
	panels_ = std::move(p_panels);
	turns_ = std::move(p_turns);
	turns_.resize(panels_.size(), 0);
	source_ = std::move(p_source);
	fixed_ = false;
}

bool Mural::turn(std::size_t p_index) {
	if (fixed_ || p_index >= panels_.size()) {
		return false;
	}
	turns_[p_index] = (turns_[p_index] + 1) % 4;
	return true;
}

std::string Mural::edge(std::size_t p_index, Side p_side) const {
	// Turned clockwise, what was on the left is now on top.
	const int first = ((static_cast<int>(p_side) - turns_[p_index]) % 4 + 4) % 4;
	return panels_[p_index][static_cast<std::size_t>(first)];
}

std::size_t Mural::first_break() const {
	std::string reaching = source_;
	for (std::size_t i = 0; i < panels_.size(); i++) {
		// Two sides that face each other are read in opposite directions.
		std::string meets = edge(i, Side::Left);
		std::reverse(meets.begin(), meets.end());
		if (meets != reaching) {
			return i;
		}
		reaching = edge(i, Side::Right);
	}
	return panels_.size();
}

void Mural::restore_whole() {
	std::fill(turns_.begin(), turns_.end(), 0);
	fixed_ = true;
}

} // namespace dagon::core
