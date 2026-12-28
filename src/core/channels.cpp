#include "core/channels.hpp"

#include <algorithm>
#include <array>

namespace dagon::core {

namespace {

constexpr std::array<int, DIVERTERS> FACES{ 2, 3, 3 };
constexpr std::array<int, DIVERTERS> TO_THE_WELL{ 1, 2, 2 };

} // namespace

// Every stone matters to where the water ends, and turning each once as he meets it, there and back, does not get there.
Outlet Channels::outlet() const {
	if (faces_[0] == 0) {
		return Outlet::Drowned;
	}
	if (faces_[1] != 2) {
		return faces_[1] == 0 ? Outlet::Crack : Outlet::Drowned;
	}
	if (faces_[2] != 2) {
		return faces_[2] == 0 ? Outlet::Bowl : Outlet::Crack;
	}
	return Outlet::Float;
}

std::size_t Channels::stones_passed() const {
	return faces_[0] == 0 ? 1 : faces_[1] != 2 ? 2 : 3;
}

bool Channels::turn(std::size_t p_index) {
	if (solved_ || p_index >= DIVERTERS) {
		return false;
	}
	faces_[p_index] = (faces_[p_index] + 1) % FACES[p_index];
	return true;
}

bool Channels::update(double p_delta) {
	const std::size_t filling = static_cast<std::size_t>(outlet());
	for (std::size_t i = 0; i < OUTLETS; i++) {
		const double rate = i == filling ? 1.0 / params_.fill_seconds : -1.0 / params_.drain_seconds;
		levels_[i] = std::clamp(levels_[i] + rate * p_delta, 0.0, 1.0);
	}
	if (solved_ || level(Outlet::Float) < 1.0) {
		return false;
	}
	solved_ = true;
	return true;
}

void Channels::restore_solved() {
	faces_ = TO_THE_WELL;
	levels_ = { 0.0, 0.0, 0.0, 1.0 };
	solved_ = true;
}

} // namespace dagon::core
