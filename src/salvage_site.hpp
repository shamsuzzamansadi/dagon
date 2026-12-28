#pragma once

#include "core/rigging.hpp"
#include "stage.hpp"

namespace dagon {

// The Shore's problem: the lifeboat, the line, the broken spar, and the brass fitting in the wreckage beyond.
class SalvageSite : public Stage {
	GDCLASS(SalvageSite, Stage)

public:
	void _ready() override;
	void _physics_process(double p_delta) override;

	// Across, with the brass in his hand: how every world past the Shore finds it.
	void restore_done();
	bool is_across() const { return rig_.is_across() && !moving_; }
	bool has_brass() const { return brass_taken_; }
	int get_spar() const { return static_cast<int>(rig_.spar()); }
	bool is_moving() const { return moving_; }

protected:
	static void _bind_methods();

private:
	struct Pose {
		float angle = 0.0f;
		godot::Vector2 foot;
	};
	static Pose pose_of(core::Spar p_spar);

	void on_used(const godot::StringName &p_id);
	void take_brass(bool p_instant);
	void settle(bool p_instant);
	void refresh();
	void draw_rig();
	// The brass over the lantern throws its pattern on any wall near enough to take it.
	void throw_pattern(float p_delta);

	core::Rigging rig_;
	Pose from_;
	Pose to_;
	Pose now_;
	float hull_ = 0.0f;
	bool moving_ = false;
	float elapsed_ = 0.0f;
	bool brass_taken_ = false;
	float net_fall_ = 0.0f;
	float carving_lit_ = 0.0f;
	bool carving_answered_ = false;
};

} // namespace dagon
