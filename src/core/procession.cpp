#include "core/procession.hpp"

#include <cmath>
#include <utility>

namespace dagon::core {

void Procession::configure(ProcessionParams p_params) {
	params_ = std::move(p_params);
	light_ = -1;
	taken_ = false;
	misses_ = 0;
}

bool Procession::set_light(int p_stand) {
	if (taken_ || p_stand == light_ || p_stand < -1 || p_stand >= static_cast<int>(params_.stands.size())) {
		return false;
	}
	light_ = p_stand;
	return true;
}

ThrownShadow Procession::shadow(float p_feet_x, float p_feet_y, int p_facing) const {
	ThrownShadow thrown;
	if (light_ < 0) {
		return thrown;
	}
	const LightStand &from = params_.stands[static_cast<std::size_t>(light_)];
	thrown.x = from.x + (p_feet_x - from.x) * params_.throw_scale;
	thrown.foot_y = from.y + (p_feet_y - from.y) * params_.throw_scale;
	thrown.facing = p_facing < 0 ? -1 : 1;
	thrown.on_wall = thrown.x >= params_.left && thrown.x <= params_.right;
	return thrown;
}

Answer Procession::judge(const ThrownShadow &p_shadow) const {
	if (!p_shadow.on_wall) {
		return Answer::Nothing;
	}
	if (std::abs(p_shadow.x - params_.gap_x) > params_.tolerance || std::abs(p_shadow.foot_y - params_.foot_y) > params_.foot_tolerance) {
		return Answer::Misplaced;
	}
	if (params_.stands[static_cast<std::size_t>(light_)].obstructed) {
		return Answer::Obstructed;
	}
	return p_shadow.facing == params_.facing ? Answer::Taken : Answer::WalksOn;
}

Answer Procession::commit(float p_feet_x, float p_feet_y, int p_facing) {
	if (taken_) {
		return Answer::Nothing;
	}
	const Answer answer = judge(shadow(p_feet_x, p_feet_y, p_facing));
	if (answer == Answer::Taken) {
		restore_taken();
	} else if (answer != Answer::Nothing) {
		misses_++;
	}
	return answer;
}

void Procession::restore_taken() {
	taken_ = true;
	light_ = -1;
}

} // namespace dagon::core
