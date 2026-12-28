#pragma once

// Plain-C++ rules for the line between the lifeboat and the broken spar. No Godot headers.
//
// The hull's weight pulls the line, the line pulls one end of the spar, and what the line is led round decides whether
// that end is dragged or lifted. The spar stands on the near side of the gully, so its foot has to be dragged toward the
// boat, low, for its head to fall away across.

namespace dagon::core {

enum class Lead {
	High, // Over the standing timber.
	Low, // Under the anchor's fluke.
};

enum class Tie {
	Head,
	Foot,
};

enum class Spar {
	Standing,
	ThrownBack, // Its head came toward the boat.
	FootHoisted, // Its foot went up in the air, and its head down into the gully.
	Across, // For good.
};

class Rigging {
public:
	// Each true if it changed anything. Re-rigging with the hull down eases the line first, so one wrong try costs
	// nothing but the walk back to the boat.
	bool lead(Lead p_lead);
	bool tie(Tie p_tie);
	// The hull goes, and the spar does what this rig makes it do.
	bool release();
	bool ease();
	void restore_across();

	Lead lead_now() const { return lead_; }
	Tie tie_now() const { return tie_; }
	Spar spar() const { return spar_; }
	bool is_released() const { return released_; }
	bool is_across() const { return spar_ == Spar::Across; }

private:
	Lead lead_ = Lead::High;
	Tie tie_ = Tie::Head;
	Spar spar_ = Spar::Standing;
	bool released_ = false;
};

} // namespace dagon::core
