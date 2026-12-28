#include "core/flee.hpp"

#include <algorithm>

namespace dagon::core {

float tide_front(const TideParams &p_tide, double p_elapsed) {
	const double moving = std::max(0.0, p_elapsed - static_cast<double>(p_tide.delay));
	const double travelled = std::max(0.0, static_cast<double>(p_tide.speed)) * moving;
	return static_cast<float>(static_cast<double>(p_tide.start_x) - travelled);
}

float follow_front(const TideParams &p_tide, double p_elapsed, double p_delta, float p_front, float p_sailor_x) {
	float next = std::min(p_front, tide_front(p_tide, p_elapsed));
	if (p_tide.max_lead > 0.0f && p_elapsed > static_cast<double>(p_tide.delay)) {
		next = std::min({ next, p_front - p_tide.creep * static_cast<float>(p_delta), p_sailor_x + p_tide.max_lead });
	}
	return next;
}

FleeEnd flee_end(const TideParams &p_tide, double p_elapsed, float p_front, float p_sailor_x, double p_fallback_seconds) {
	if (p_sailor_x >= p_front - p_tide.reach) {
		return FleeEnd::Overtaken;
	}
	if (p_elapsed >= p_fallback_seconds) {
		return FleeEnd::Fallback;
	}
	return FleeEnd::None;
}

} // namespace dagon::core
