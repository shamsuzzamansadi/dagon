#include "core/counterpoise.hpp"

namespace dagon::core {

namespace {

// The beam alone is a little heavy on the right. The rest are the stones' own weight times how far out they lie.
constexpr int BEAM = 1;
constexpr int SILL_GIVES_AT = 4;

int near_moment(NearStone p_stone) {
	switch (p_stone) {
		case NearStone::BeamLeft:
			return -3;
		case NearStone::BeamMiddle:
			return -1;
		case NearStone::BeamRight:
			return 1;
		case NearStone::Ledge:
			break;
	}
	return 0;
}

} // namespace

int Counterpoise::moment() const {
	return BEAM + near_moment(near_) + (far_ == FarStone::Beam ? 2 : 0);
}

Tilt Counterpoise::tilt() const {
	const int now = moment();
	return now < 0 ? Tilt::LeftDown : now > 0 ? Tilt::RightDown : Tilt::Level;
}

void Counterpoise::settle() {
	open_ = open_ || moment() >= SILL_GIVES_AT;
}

bool Counterpoise::drop_near() {
	if (near_ != NearStone::Ledge) {
		return false;
	}
	near_ = NearStone::BeamLeft;
	settle();
	return true;
}

bool Counterpoise::drop_far() {
	if (far_ != FarStone::Ledge) {
		return false;
	}
	far_ = FarStone::Beam;
	settle();
	return true;
}

bool Counterpoise::can_push_near(int p_direction) const {
	if (near_ == NearStone::Ledge || p_direction == 0) {
		return false;
	}
	return p_direction > 0 ? near_ != NearStone::BeamRight : near_ != NearStone::BeamLeft;
}

// Between the beam's end and the bank only while the two are level: nobody pushes that stone up a step.
bool Counterpoise::can_push_far(int p_direction) const {
	if (far_ == FarStone::Ledge || p_direction == 0) {
		return false;
	}
	const bool level_with_bank = tilt() == Tilt::Level;
	return level_with_bank && (p_direction > 0 ? far_ == FarStone::Beam : far_ == FarStone::Bank);
}

bool Counterpoise::push_near(int p_direction) {
	if (!can_push_near(p_direction)) {
		return false;
	}
	near_ = static_cast<NearStone>(static_cast<int>(near_) + (p_direction > 0 ? 1 : -1));
	settle();
	return true;
}

bool Counterpoise::push_far(int p_direction) {
	if (!can_push_far(p_direction)) {
		return false;
	}
	far_ = p_direction > 0 ? FarStone::Bank : FarStone::Beam;
	settle();
	return true;
}

void Counterpoise::restore_open() {
	near_ = NearStone::BeamRight;
	far_ = FarStone::Beam;
	open_ = true;
}

} // namespace dagon::core
