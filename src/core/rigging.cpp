#include "core/rigging.hpp"

namespace dagon::core {

bool Rigging::lead(Lead p_lead) {
	if (is_across() || p_lead == lead_) {
		return false;
	}
	ease();
	lead_ = p_lead;
	return true;
}

bool Rigging::tie(Tie p_tie) {
	if (is_across() || p_tie == tie_) {
		return false;
	}
	ease();
	tie_ = p_tie;
	return true;
}

bool Rigging::release() {
	if (released_) {
		return false;
	}
	released_ = true;
	if (tie_ == Tie::Head) {
		spar_ = Spar::ThrownBack;
	} else {
		spar_ = lead_ == Lead::High ? Spar::FootHoisted : Spar::Across;
	}
	return true;
}

bool Rigging::ease() {
	if (!released_ || is_across()) {
		return false;
	}
	released_ = false;
	spar_ = Spar::Standing;
	return true;
}

void Rigging::restore_across() {
	lead_ = Lead::Low;
	tie_ = Tie::Foot;
	released_ = true;
	spar_ = Spar::Across;
}

} // namespace dagon::core
