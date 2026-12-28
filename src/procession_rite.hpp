#pragma once

#include "core/procession.hpp"
#include "stage.hpp"

#include <vector>

namespace dagon {

// The procession cut in the wall, the place left empty at its head, and the stone across the way that waits on it.
class ProcessionRite : public Stage {
	GDCLASS(ProcessionRite, Stage)

public:
	void _ready() override;
	void _physics_process(double p_delta) override;

	void restore_taken();
	bool is_taken() const { return rule_.is_taken(); }
	int get_light() const { return rule_.light(); }
	int get_misses() const { return rule_.misses(); }
	bool is_answering() const { return answering_ > 0.0f; }
	bool is_seal_down() const { return seal_ >= 1.0f; }

protected:
	static void _bind_methods();

private:
	void on_used(const godot::StringName &p_id);
	void stand_still();
	void carry_light(bool p_carried) const;
	void show_shadow();
	void show_figures();
	void show_seal();

	core::Procession rule_;
	std::vector<float> stand_x_;
	core::Answer answer_ = core::Answer::Nothing;
	float answering_ = 0.0f;
	core::ThrownShadow held_;
	float seal_ = 0.0f;
	float bowing_ = 0.0f;
};

} // namespace dagon
